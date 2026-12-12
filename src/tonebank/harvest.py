"""Harvest pipeline: conversations in, a history per topic and scope out.

tonebank finds every rule-like statement, files it under its scope and topic, and lists each topic in time order with
the date, the chat title and the user's own words. It does not decide which statement is current: that is for the
person ticking candidates.md, or the coding agent helping them (see AGENTS.md or `tonebank guide`).
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from . import candidates as cand
from .classify import _TASK_WORDS, assign_scope, classify_task
from .config import UNSCOPED, Config
from .detect import (
    MAX_TURN_CHARS,
    analyse,
    clean_turn,
    fallback_rule,
    rule_sentences_at,
    sentence_key,
    split_sentences,
)
from .errors import UserError
from .models import Conversation, Pair, Statement
from .parsers import parse_ts
from .redact import compile_names, redact
from .releases import affirms, mention_kind, one_off, release_language, take_back_cue
from .rulekinds import kind_of, structured_rules
from .topics import (
    TONE,
    UNSORTED,
    phrase_key,
    phrase_topic,
    topic_of_rule,
    topic_of_sentence,
)


@dataclass
class HarvestResult:
    conversations: int = 0
    by_source: dict[str, int] = field(default_factory=dict)
    corrections: int = 0
    skipped_long: int = 0
    skipped_undated: int = 0
    skipped_scope: int = 0
    warnings: list[str] = field(default_factory=list)
    statements: list[Statement] = field(default_factory=list)

    @property
    def rules(self) -> int:
        return len(self.statements)

    @property
    def topics(self) -> int:
        return len({(s.scope, s.topic) for s in self.statements})

    def stats(self) -> dict[str, int]:
        return {
            "conversations": self.conversations,
            "claude_ai": self.by_source.get("claude.ai", 0),
            "claude_code": self.by_source.get("claude-code", 0),
            "transcripts": self.by_source.get("transcript", 0),
            "corrections": self.corrections,
            "statements": len(self.statements),
            "topics": self.topics,
        }


def parse_since(value: str) -> datetime:
    dt = parse_ts(value.strip() if value else value)
    if dt is None:
        raise UserError(f"--since: cannot read '{value}' as a date (use YYYY-MM-DD)")
    return dt


def redact_rule(text: str, names) -> str:  # noqa: ANN001
    """Redact a rule exactly like every other harvested text: emails, URLs, phone numbers, money-like numbers and
    the names you list. A listed name inside a sign-off or banned phrase becomes [name]."""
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


_LEAD_CLAUSE = re.compile(r"^(?:for|on|in|at|when|with)\s+[\w' -]{2,40}\.$", re.I)


def _stray_clause(rule: str, quotes: list[str], rules: list[str], n: int) -> bool:
    """ "For Snapboard captions, keep it under 40 words." also reads as the rule "For Snapboard captions.": the leading
    clause of a sentence that has a rule of its own is not a rule."""
    if not _LEAD_CLAUSE.match(rule):
        return False
    return any(m != n and quotes[m] == quotes[n] and structured_rules(rules[m]) for m in range(len(rules)))


_SPLIT_RAW = re.compile(r"(?<=[.!?])\s+|\n+")


def verbatim(raw: str, sentence: str) -> str:
    """The user's own words for a statement: the shortest piece of the raw message (cut at sentence ends and line
    breaks, never edited) that holds the sentence the rule was read from. When no such piece is found, the whole
    message. The result is always an exact slice of `raw`."""
    key = sentence_key(sentence)
    if not key:
        return raw.strip()
    pieces = _piece_spans(raw)
    best: str | None = None
    for a in range(len(pieces)):  # one piece, then two or three neighbours (a clause that is split across a full stop)
        for width in (1, 2, 3):
            if a + width > len(pieces):
                continue
            span = raw[pieces[a][0] : pieces[a + width - 1][1]]
            if key in sentence_key(span) or key in {sentence_key(x) for x in split_sentences(clean_turn(span))}:
                if best is None or len(span) < len(best):
                    best = span
                break
    return (best or raw).strip()


def _piece_spans(raw: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    pos = 0
    for m in _SPLIT_RAW.finditer(raw):
        if raw[pos : m.start()].strip():
            spans.append((pos, m.start()))
        pos = m.end()
    if raw[pos:].strip():
        spans.append((pos, len(raw)))
    return spans


def _stamp(conv: Conversation, turn_index: int) -> datetime | None:
    t = conv.turns[turn_index].ts or conv.created
    if t is None:
        return None
    return t.astimezone(timezone.utc).replace(tzinfo=None) if t.tzinfo else t


def _position(raw: str, sentence: str) -> int:
    key = sentence_key(sentence)
    for n, x in enumerate(split_sentences(clean_turn(raw))):
        if key and key in sentence_key(x):
            return n
    return 0


def _when(stamp: datetime | None, conv_no: int, turn: int, pos: int, n: int) -> tuple:
    if stamp is None:
        return (1, "", conv_no, turn, pos, n)
    return (0, stamp.isoformat(), conv_no, turn, pos, n)


def _sid(scope: str, topic: str, conv_id: str, turn: int, pos: int, rule: str) -> str:
    return hashlib.sha1(f"{scope}|{topic}|{conv_id}|{turn}|{pos}|{rule}".encode()).hexdigest()[:8]


MAX_MENTION_WORDS = 40


def harvest(
    convs: list[Conversation],
    cfg: Config,
    since: datetime | None = None,
    scopes: list[str] | None = None,
) -> HarvestResult:
    res = HarvestResult()
    names = compile_names(cfg.redact_names)
    if scopes:
        unknown = [s for s in scopes if s not in cfg.scope_order()]
        if unknown:
            raise UserError(f"--scope: unknown scope {', '.join(unknown)} (available: {', '.join(cfg.scope_order())})")
    seen_ids: set[str] = set()
    found: list[Statement] = []
    pending: list[tuple[Statement, str, str]] = []  # mentions: (statement, sentence, the draft it answered)
    covered_by_chat: list[tuple[Conversation, str, str, str, str, set[str], int]] = []
    conv_no = 0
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
        conv_no += 1
        task = classify_task(conv)
        res.conversations += 1
        res.by_source[conv.source] = res.by_source.get(conv.source, 0) + 1
        tcs, long_n = analyse(conv, cfg.threshold)
        res.skipped_long += long_n
        title = redact(conv.title, names)
        date = conv.created.strftime("%Y-%m-%d") if conv.created else ""
        covered: dict[int, set[str]] = {}  # turn -> keys of the sentences a rule was read from
        for tc in tcs:
            res.corrections += 1
            raw = conv.turns[tc.index].text
            sures = tc.sure or [False] * len(tc.rules)
            standing = tc.standing or [False] * len(tc.rules)
            sources = tc.sources or tc.rules
            quotes = [verbatim(raw, x) for x in sources]
            covered.setdefault(tc.index, set()).update(sentence_key(x) for x in (tc.covered or []))
            for n, (r, tpair, sure, stand, src) in enumerate(
                zip(tc.rules, tc.pairs, sures, standing, sources, strict=False)
            ):
                covered[tc.index].add(sentence_key(src))
                pair = Pair(redact(tpair.before, names), redact(tpair.after, names)) if tpair else None
                if _stray_clause(r, quotes, tc.rules, n):
                    continue
                own_task, _named = _limit_task(r, raw, task)
                listed = stand and tc.cues[:1] in (["rules_list"], ["standing"])
                rule = redact(r, names)
                topic = topic_of_rule(r)
                pos = _position(raw, src)
                found.append(
                    Statement(
                        _sid(scope, topic, conv.id, tc.index, pos, rule),
                        scope,
                        topic,
                        "general" if listed else own_task,
                        rule,
                        redact(verbatim(raw, src), names),
                        date,
                        title,
                        conv.id,
                        _when(_stamp(conv, tc.index), conv_no, tc.index, pos, n),
                        "rule",
                        bool(sure),
                        bool(listed),
                        pair,
                    )
                )
        covered_by_chat.append((conv, title, date, scope, task, covered, conv_no))
        # sentences that talk about a topic in release-type words ("hashtags are your call now"): not rules, but
        # they belong in the history of what they talk about
        for i, t in enumerate(conv.turns):
            if t.role != "human" or len(t.text) > MAX_TURN_CHARS:
                continue
            prev = conv.turns[i - 1].text[:3000] if i and conv.turns[i - 1].role == "assistant" else ""
            sents = [" ".join(x.split()) for x in split_sentences(clean_turn(t.text))]
            for text, k in _mention_spans(sents, i, covered.get(i, set())):
                st = Statement(
                    "",
                    scope,
                    UNSORTED,
                    task,
                    redact(text, names),
                    redact(verbatim(t.text, text), names),
                    date,
                    title,
                    conv.id,
                    _when(_stamp(conv, i), conv_no, i, k, 0),
                    mention_kind(text),
                )
                pending.append((st, text, prev))
    # the recurrence guarantee: a rule-shaped sentence written in two or more chats always gets a place
    found += _recurring(covered_by_chat, names)
    phrases: dict[str, dict[str, str]] = {}  # scope -> key -> as written
    for s in found:
        for r in structured_rules(s.rule):
            if r.kind in ("ban", "replace", "use", "lift"):
                v = r.value.split(">")[0]
                phrases.setdefault(s.scope, {}).setdefault(phrase_key(v), v)
    for st, sent, prev in pending:
        topic = topic_of_sentence(sent, phrases.get(st.scope, {}), prev)
        if topic is None:
            if not release_language(sent) and not (take_back_cue(sent) and st.when[3] == 0):
                continue  # "still" or "stays" in a sentence that names no topic is not a statement about a rule
            topic = UNSORTED
        st.topic = topic
        st.id = _sid(st.scope, topic, st.conv_id, st.when[3], st.when[4], st.rule)
        found.append(st)
    for st in found:  # a statement filed by its words only (a recurring sentence) is placed like a mention
        if st.kind == "rule" and st.topic == TONE and not structured_rules(st.rule):
            st.topic = topic_of_sentence(st.rule, phrases.get(st.scope, {})) or topic_of_rule(st.rule)
    _finish(found)
    order = cfg.scope_order()
    found.sort(key=lambda s: (cand.scope_rank(s.scope, order), s.scope, cand.topic_rank(s.topic), s.when, s.id))
    res.statements = found
    return res


def _can_mention(text: str, turn: int, covered: set[str]) -> bool:
    """A sentence that is not a rule but talks about one in release-type words (or says that it still holds), and is
    not about this draft only."""
    if sentence_key(text) in covered or len(text.split()) > MAX_MENTION_WORDS or one_off(text):
        return False
    if turn == 0:  # the first message is the task: only a take-back cue counts there
        return take_back_cue(text)
    return release_language(text) or affirms(text)


def _mention_spans(sents: list[str], turn: int, covered: set[str]) -> list[tuple[str, int]]:
    """(text, position) of each statement of a turn that talks about a rule without stating one. A sentence that names
    a topic, followed by a sentence that only says "it" or "them" ("About the exclamation marks. Use them when they
    fit."), is one statement."""
    out: list[tuple[str, int]] = []
    used: set[int] = set()
    for k in range(len(sents) - 1):
        a, b = sents[k], sents[k + 1]
        if k in used or sentence_key(a) in covered or sentence_key(b) in covered:
            continue
        if (
            topic_of_sentence(a, {}) is not None
            and topic_of_sentence(b, {}) is None
            and _PRONOUN_ONLY.search(b)
            and _can_mention(f"{a} {b}", turn, covered)
            and not (turn == 0 and k == 0)
        ):
            out.append((f"{a} {b}", k))
            used |= {k, k + 1}
    for k, sent in enumerate(sents):
        if k in used or (turn == 0 and k == 0) or not _can_mention(sent, turn, covered):
            continue
        if (
            k > 0
            and topic_of_sentence(sent, {}) is None
            and _PRONOUN_ONLY.search(sent)
            and sentence_key(sents[k - 1]) not in covered
            and (k - 1) not in used
            and not _can_mention(sents[k - 1], turn, covered)
        ):
            sent = f"{sents[k - 1]} {sent}"  # "Remember the word I banned in February? It can come back now."
        out.append((sent, k))
    return sorted(out, key=lambda p: p[1])


_PRONOUN_ONLY = re.compile(r"\b(?:it|them|that|those|these)\b", re.I)


def _recurring(metas, names) -> list[Statement]:  # noqa: ANN001
    """The recurrence guarantee: a rule-shaped sentence (see detect.rule_sentences_at) that the user wrote in two or
    more chats always lands in a history, even when no rule shape read it."""
    per_chat: list[dict[str, tuple[int, str]]] = []
    where: dict[str, set[int]] = {}
    for n, (conv, *_rest) in enumerate(metas):
        mine: dict[str, tuple[int, str]] = {}
        for turn, x in rule_sentences_at(conv):
            mine.setdefault(sentence_key(x), (turn, x))
        per_chat.append(mine)
        for k in mine:
            where.setdefault(k, set()).add(n)
    out: list[Statement] = []
    for k, chats in where.items():
        if len(chats) < 2 or not k:
            continue
        for n in sorted(chats):
            conv, title, date, scope, task, covered, conv_no = metas[n]
            turn, x = per_chat[n][k]
            if any(k in keys for keys in covered.values()):
                continue
            pos = _position(conv.turns[turn].text, x)
            rule = redact(fallback_rule(x), names)
            if _LEAD_CLAUSE.match(rule):
                continue  # the leading clause of a longer sentence ("For Snapboard captions, ...")
            out.append(
                Statement(
                    _sid(scope, TONE, conv.id, turn, pos, rule),
                    scope,
                    TONE,
                    task,
                    rule,
                    redact(verbatim(conv.turns[turn].text, x), names),
                    date,
                    title,
                    conv.id,
                    _when(_stamp(conv, turn), conv_no, turn, pos, 1),
                )
            )
    return out


def _relabel_phrases(statements: list[Statement]) -> None:
    """A phrase topic is headed by the phrase as the user first wrote it (`time-honoured`), whatever the other
    statements of the topic spell (`time honoured`)."""
    shown: dict[tuple[str, str], str] = {}
    for s in sorted(statements, key=lambda s: s.when):
        if s.topic.startswith("phrase '") and s.kind == "rule":
            for r in structured_rules(s.rule):
                if r.kind in ("ban", "replace", "use", "lift", "opener"):
                    v = r.value.partition(":")[2] if r.kind == "opener" else r.value.split(">")[0]
                    if phrase_topic(v) == s.topic:
                        shown.setdefault((s.scope, s.topic), v.strip().lower())
    for s in statements:
        if (s.scope, s.topic) in shown:
            s.topic = f"phrase '{shown[(s.scope, s.topic)]}'"


def _finish(statements: list[Statement]) -> None:
    """Recurrence counts, and the one case in which tonebank pre-ticks: a topic whose whole history is one rule."""
    _relabel_phrases(statements)
    chats: dict[tuple[str, str, str], set[str]] = {}
    keys: dict[tuple[str, str], set[str]] = {}
    for s in statements:
        k = sentence_key(s.rule)
        chats.setdefault((s.scope, s.topic, k), set()).add(s.conv_id)
        keys.setdefault((s.scope, s.topic), set()).add(k)
    for s in statements:
        s.id = _sid(s.scope, s.topic, s.conv_id, s.when[3], s.when[4], s.rule)
        s.recurrence = len(chats[(s.scope, s.topic, sentence_key(s.rule))])
    for (scope, topic), ks in keys.items():
        mine = [s for s in statements if s.scope == scope and s.topic == topic]
        if (
            scope != UNSCOPED
            and len(ks) == 1
            and all(s.kind == "rule" for s in mine)
            and (mine[0].recurrence >= 2 or any(s.listed for s in mine))
            and any(s.sure for s in mine)
        ):
            for s in mine:
                s.checked = True


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")
