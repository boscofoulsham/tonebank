"""Harvest pipeline: conversations in, ranked candidate rules out."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from . import candidates as cand
from .classify import _TASK_WORDS, assign_scope, classify_task, matching_scopes
from .cluster import cluster_all
from .config import UNSCOPED, Config
from .detect import MAX_TURN_CHARS, analyse, clean_turn, fallback_rule, rule_sentences, sentence_key, split_sentences
from .errors import UserError
from .models import Candidate, Conversation, Occurrence, Pair
from .parsers import parse_ts
from .redact import compile_names, redact
from .retract import Release, contested_by, one_off, take_back_cue
from .rulekinds import QUOTE_RE, kind_of, structured_rules
from .termclash import edges_of, term_key

MAX_DRAFT_CHARS = 20_000  # of one accepted draft that is kept for the clash check


@dataclass
class HarvestResult:
    conversations: int = 0
    by_source: dict[str, int] = field(default_factory=dict)
    corrections: int = 0
    rules: int = 0
    skipped_long: int = 0
    skipped_undated: int = 0
    skipped_scope: int = 0
    warnings: list[str] = field(default_factory=list)
    candidates: list[Candidate] = field(default_factory=list)
    drafts: dict[str, list[str]] = field(default_factory=dict)  # scope -> each accepted draft as a `term_key`
    edges: dict[str, list[tuple[str, str]]] = field(default_factory=dict)  # scope -> (opening, closing) of each draft
    retractions: list[str] = field(
        default_factory=list
    )  # lines for "Conflicts to resolve": rules a later chat may have taken back

    def stats(self) -> dict[str, int]:
        return {
            "conversations": self.conversations,
            "claude_ai": self.by_source.get("claude.ai", 0),
            "claude_code": self.by_source.get("claude-code", 0),
            "transcripts": self.by_source.get("transcript", 0),
            "corrections": self.corrections,
            "rules": self.rules,
            "candidates": len(self.candidates),
        }


def parse_since(value: str) -> datetime:
    dt = parse_ts(value.strip() if value else value)
    if dt is None:
        raise UserError(f"--since: cannot read '{value}' as a date (use YYYY-MM-DD)")
    return dt


def redact_rule(text: str, names) -> str:  # noqa: ANN001
    """Redact a rule exactly like every other harvested text: emails, URLs, phone numbers, money-like
    numbers and the names you list. A listed name inside a sign-off or banned phrase becomes [name], so
    type the literal value into candidates.md yourself if you want it in the skill."""
    return redact(text, names)


_OWN_NOUN = {
    "hashtags": re.compile(r"\bhashtags?\b", re.I),
    "subjects": re.compile(r"\bsubject\s+lines?\b", re.I),
}


def _limit_task(rule: str, turn_text: str, task: str) -> tuple[str, bool]:
    """A limit that names its own kind of writing anywhere in its sentence ("keep emails under 100 words", "On social
    posts, at most 3 emojis", "At most 3 emojis for Snapboard", "for newsletters, no emojis") belongs to that kind of
    writing, whatever the rest of the chat was about. The second value says that the sentence named it."""
    kind, group = kind_of(rule)
    if kind not in ("limit", "format") or not turn_text:
        return task, False
    own = _OWN_NOUN.get(group.split(":", 1)[-1])
    for sent in re.split(r"(?<=[.!?])\s+|\n+|;\s*", turn_text):
        pieces = [sent, *re.split(r",\s+", sent)]
        if not any(s.text == rule for piece in pieces for s in structured_rules(piece)):
            continue
        text = (
            own.sub(" ", sent) if own else sent
        )  # "at most 3 hashtags" names the limit's thing, not a kind of writing
        hits = [t for t in ("email", "social", "code", "docs") if _TASK_WORDS[t].search(text)]
        if len(hits) == 1:
            return hits[0], True
    return task, False


def harvest(
    convs: list[Conversation],
    cfg: Config,
    since: datetime | None = None,
    scopes: list[str] | None = None,
    min_seen: int = 1,
    promote: bool = True,
) -> HarvestResult:
    res = HarvestResult()
    names = compile_names(cfg.redact_names)
    if scopes:
        unknown = [s for s in scopes if s not in cfg.scope_order()]
        if unknown:
            raise UserError(f"--scope: unknown scope {', '.join(unknown)} (available: {', '.join(cfg.scope_order())})")
    occurrences: list[Occurrence] = []
    seen_ids: set[str] = set()
    chat_scopes: list[set[str]] = []
    metas: list[tuple[Conversation, str, str, str, str, set[str]]] = []  # chat, title, date, scope, task, covered keys
    releases: list[Release] = []  # every sentence that carries release-type language (see retract)
    for conv in convs:
        if conv.id in seen_ids:
            continue
        seen_ids.add(conv.id)
        if since is not None:
            if conv.created is None:
                res.skipped_undated += 1
                continue
            if conv.created < since:
                continue
        scope = assign_scope(conv, cfg)
        if scopes and scope not in scopes:
            res.skipped_scope += 1
            continue
        task = classify_task(conv)
        chat_scopes.append(matching_scopes(conv, cfg))
        res.conversations += 1
        res.by_source[conv.source] = res.by_source.get(conv.source, 0) + 1
        found, long_n = analyse(conv, cfg.threshold)
        res.skipped_long += long_n
        mine = accepted_drafts(conv, {tc.index for tc in found})
        if mine:
            res.drafts.setdefault(scope, []).extend(term_key(redact(d[:MAX_DRAFT_CHARS], names)) for d in mine)
            res.edges.setdefault(scope, []).extend(edges_of(redact(d[:MAX_DRAFT_CHARS], names)) for d in mine)
        title = redact(conv.title, names)
        date = conv.created.strftime("%Y-%m-%d") if conv.created else ""
        releases += _release_sentences(conv, scope, date, names)
        metas.append((conv, title, date, scope, task, {sentence_key(x) for tc in found for x in (tc.covered or [])}))
        for tc in found:
            res.corrections += 1
            sures = tc.sure or [False] * len(tc.rules)
            standing = tc.standing or [False] * len(tc.rules)
            for r, tpair, sure, stand in zip(tc.rules, tc.pairs, sures, standing, strict=False):
                res.rules += 1
                pair = None
                if tpair:
                    pair = Pair(redact(tpair.before, names), redact(tpair.after, names))
                own_task, named = _limit_task(r, conv.turns[tc.index].text, task)
                listed = stand and tc.cues[:1] in (["rules_list"], ["standing"])
                occurrences.append(
                    Occurrence(
                        redact_rule(r, names),
                        conv.id,
                        title,
                        date,
                        scope,
                        "general" if listed else own_task,
                        tc.score,
                        tc.cues,
                        pair,
                        sure,
                        False,
                        stand,
                        named and not listed,
                    )
                )
    occurrences += _recurring_sentences(metas, names)
    found_c = cluster_all(
        occurrences,
        cfg.default_scope,
        cfg.similarity,
        promote=promote,
        linked=linked_scopes(chat_scopes),
        drafts=res.drafts,
        edges=res.edges,
    )
    res.candidates += [c for c in found_c if c.seen >= min_seen]
    res.retractions = hold_contested(res.candidates, releases, cfg.default_scope)
    order = cfg.scope_order()
    res.candidates.sort(
        key=lambda c: (
            cand.scope_rank(c.scope, order),
            c.scope,
            cand.task_rank(c.task),
            -c.seen,
            -c.occurrences,
            c.text.lower(),
        )
    )
    return res


def _release_sentences(conv: Conversation, scope: str, date: str, names) -> list[Release]:  # noqa: ANN001
    """Every instruction sentence the user wrote, and windows of a sentence and the next one or two in the same message
    ("Remember the word I banned? Use it whenever you like now."): `retract` holds a rule on any later sentence that
    names it without restating it. The first message of a chat is mostly the task, which names its topic, so only
    its sentences that carry release-type language count."""
    out: list[Release] = []
    for i, t in enumerate(conv.turns):
        if t.role != "human" or len(t.text) > MAX_TURN_CHARS:
            continue
        prev = conv.turns[i - 1].text[:3000] if i and conv.turns[i - 1].role == "assistant" else ""
        sents = [" ".join(s.split()) for s in split_sentences(clean_turn(t.text))]
        for k, sent in enumerate(sents):
            if len(sent.split()) <= 40 and not one_off(sent) and (i > 0 or take_back_cue(sent)):
                out.append(Release(conv.id, date, scope, redact(sent, names), prev=prev, first_message=i == 0))
            for width in (2, 3):
                if k + width > len(sents):
                    continue
                window = " ".join(sents[k : k + width])
                trail = sents[k + 1 : k + width]
                if len(window.split()) > 60 or one_off(window):
                    continue
                if i == 0:  # the task is the first sentence; a take-back is read from the sentences after it
                    if k >= 1 and take_back_cue(window):
                        out.append(Release(conv.id, date, scope, redact(window, names), prev=prev, first_message=True))
                elif any(Release("", "", "", x).pronoun for x in trail) and not any(QUOTE_RE.search(x) for x in trail):
                    out.append(
                        Release(conv.id, date, scope, redact(window, names), prev=prev, lead=redact(sents[k], names))
                    )
    return out


def hold_contested(candidates: list[Candidate], releases: list[Release], default_scope: str) -> list[str]:
    """Fail closed (see `retract`): a rule whose term a later sentence mentions with release-type language is never
    pre-ticked. It is marked `contested` and a line for "Conflicts to resolve" says which sentence, and when."""
    lines: list[str] = []
    for c in candidates:
        if c.scope == UNSCOPED or not releases:
            continue
        mine = [
            r
            for r in releases
            if c.scope in (r.scope, default_scope) or r.scope in (default_scope, UNSCOPED) or bool(c.promoted)
        ]
        hits = contested_by(c.text, c.first, c.last, mine)
        if not hits:
            continue
        hit = max(hits, key=lambda r: r.date)
        more = f" (+{len(hits) - 1} more)" if len(hits) > 1 else ""
        seen = f"seen in {c.seen} conversation{'s' if c.seen != 1 else ''}"
        when = f", {c.first if c.first == c.last else c.first + ' to ' + c.last}" if c.last else ""
        c.contested = f'"{hit.text}" ({hit.date or "undated"})'
        c.confidence = "low"
        lines.append(
            f"'{c.text}' ({c.scope}, {c.task}; {seen}{when}) may have been taken back by {c.contested}{more}; "
            "left unticked: tick it only if the rule still stands"
        )
    return lines


def accepted_drafts(conv: Conversation, corrected: set[int]) -> list[str]:
    """The text of every assistant turn the user did not correct next: the drafts that were kept, in full."""
    return [t.text for j, t in enumerate(conv.turns) if t.role == "assistant" and t.text and (j + 1) not in corrected]


def _recurring_sentences(metas, names) -> list[Occurrence]:  # noqa: ANN001
    """The recurrence guarantee: a rule-shaped sentence (see detect.rule_sentences) that the user wrote in two or
    more chats always reaches `candidates.md`, even when no rule shape read it. These are marked low confidence
    (never pre-ticked) and carry the sentence as written."""
    sentences: list[dict[str, str]] = []  # per chat: key -> sentence
    chats: dict[str, set[int]] = {}
    for n, (conv, *_rest) in enumerate(metas):
        mine: dict[str, str] = {}
        for x in rule_sentences(conv):
            mine.setdefault(sentence_key(x), x)
        sentences.append(mine)
        for k in mine:
            chats.setdefault(k, set()).add(n)
    out: list[Occurrence] = []
    for k, where in chats.items():
        if len(where) < 2 or not k:
            continue
        for n in sorted(where):
            conv, title, date, scope, task, covered = metas[n]
            if k in covered:
                continue
            out.append(
                Occurrence(
                    redact_rule(fallback_rule(sentences[n][k]), names),
                    conv.id,
                    title,
                    date,
                    scope,
                    task,
                    0,
                    [],
                    None,
                    False,
                    True,
                )
            )
    return out


LINK_SHARE = 0.25  # scopes whose chats overlap by this share of the smaller one's chats may be one business


def linked_scopes(chat_scopes: list[set[str]]) -> list[frozenset[str]]:
    """Pairs of scopes that co-occur: at least two chats name both, and they are at least a quarter of the chats of
    the scope with fewer. A product and its company split in two scopes look like this; a rule both of them state
    says nothing about other businesses."""
    counts: dict[str, int] = {}
    both: dict[frozenset[str], int] = {}
    for sc in chat_scopes:
        for a in sc:
            counts[a] = counts.get(a, 0) + 1
        for a in sc:
            for b in sc:
                if a < b:
                    both[frozenset((a, b))] = both.get(frozenset((a, b)), 0) + 1
    return [pair for pair, n in both.items() if n >= 2 and n / min(counts[x] for x in pair) >= LINK_SHARE]


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")
