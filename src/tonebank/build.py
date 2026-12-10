"""tonebank build: accepted rules in candidates.md -> SKILL.md files, STYLE.md and a changelog."""

from __future__ import annotations

import contextlib
import io
import json
import re
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from . import __version__
from .candidates import Item
from .classify import TASKS
from .cluster import canon_tokens, distinguishers, jaccard
from .config import UNSCOPED, Config, slug
from .errors import UserError
from .recency import (
    contradicts,
    dispute_key,
    fold_value,
    item_label,
    limits_stand_apart,
    opener_clash,
    pair_key,
    reliable,
)
from .recency import fold_value as _fold_value
from .redact import redact
from .rulekinds import ban_key, conflict_key, ends_with_closing, has_signoff, is_lift, kind_of, structured_rules
from .skillcheck import validate_skill
from .stamp import PLACEHOLDER, after_stamp, atomic_write, is_unedited, stamp
from .termclash import ban_list_phrases, breaks_opener, mentions, opener_bans, phrase_in, term_key, term_use

STATE_FILE = ".tonebank-state.json"
DRAFTS_FILE = "drafts.json"
MAX_SCOPE_CHARS = 4_000_000  # of all drafts kept for one scope
CHANGELOG = "BUILD-CHANGELOG.md"
CHANGELOG_HEAD = "# tonebank build changelog\n\n" + PLACEHOLDER + "\n"
ZIP_DIR = "zips"
MAX_EXAMPLES = 4
MAX_DESCRIPTION = 200  # the Agent Skills limit is 1024; one claude.ai help article says 200, so stay under both

TASK_LABEL = {
    "email": "Email",
    "social": "Social post",
    "code": "Code and commit",
    "docs": "Document",
    "general": "General writing",
}
TASK_USE = {
    "email": "drafting, rewriting or replying to emails",
    "social": "writing or editing social media posts and captions",
    "code": "writing code comments, commit messages, pull request text and technical replies",
    "docs": "writing or editing documents, reports, READMEs and other long-form text",
    "general": "writing or editing any text",
}


@dataclass
class Rule:
    text: str
    seen: int | None
    examples: list[tuple[str, str]] = field(default_factory=list)
    kind: str = "free"  # ban | signoff | limit | spelling | person | format | free
    group: str = ""  # parameter group: only one rule per group is built (the most repeated value)
    phrases: list[tuple[str, int]] = field(default_factory=list)  # banned phrases with their counts
    sources: str = ""  # the chats it came from, as written in candidates.md
    first: str = ""  # dates of its oldest and newest chat ("" when unknown)
    last: str = ""
    phrase_dates: dict[str, tuple[str, str]] = field(default_factory=dict)  # a pooled ban's dates, per phrase
    standing: bool = False  # a chat stated it as a standing rule or a change
    scoped: bool = False  # the user named the kind of writing the rule is for
    phrase_standing: dict[str, bool] = field(default_factory=dict)
    phrase_hand: dict[str, bool] = field(default_factory=dict)  # True: only hand-written rules gave this phrase


@dataclass
class SkillPlan:
    name: str
    scope: str
    task: str  # "" for a per-scope skill with one section per task type
    sections: list[tuple[str, list[Rule]]]
    path: Path

    @property
    def rules(self) -> list[Rule]:
        return [r for _, rs in self.sections for r in rs]


@dataclass
class BuildReport:
    written: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    retired: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)
    changes: list[str] = field(default_factory=list)  # changelog lines
    skills: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)  # rules deliberately left out, and why
    disputes: list[str] = field(default_factory=list)  # ticked rules that contradict each other: neither is built
    left_out: list[str] = field(default_factory=list)  # ticked rules that contradicted another and are not built
    unplaced: list[str] = field(default_factory=list)  # ticked lines of candidates.md that no skill could take
    skipped: list[str] = field(default_factory=list)  # checks that could not run, and why
    clashes: list[str] = field(
        default_factory=list
    )  # a word banned in one skill and asked for in another it loads with
    dry_run: bool = False

    @property
    def would_change(self) -> bool:
        return bool(self.written or self.removed or self.retired)


def skill_name(scope: str, task: str) -> str:
    tail = f"-{slug(task, 20)}-style"
    return f"{slug(scope, 64 - len(tail))}{tail}"


def _sentence(text: str) -> str:
    t = " ".join(text.split())
    if not t:
        return t
    t = t[0].upper() + t[1:]
    return t if t[-1] in ".!?\"'”’)" else t + "."


def _ban_rule(phrases: dict[str, list]) -> Rule:
    """One rule listing every banned phrase, most repeated first."""
    ranked = sorted(phrases.values(), key=lambda v: (-v[1], v[0].lower()))
    shown = ", ".join(f"'{p}'" for p, *_ in ranked)
    text = f"Never use '{ranked[0][0]}'." if len(ranked) == 1 else f"Never use these words or phrases: {shown}."
    return Rule(text, max(n for _, n, *_ in ranked), [], "ban", "", [(p, n) for p, n, *_ in ranked])


def _dictated(text: str) -> int:
    """1 if the rule text still holds a spoken punctuation word, else 0 (only used to break a tie)."""
    return int(re.search(r"\b(?:period|comma|full stop|new line|new paragraph)\b", text, re.I) is not None)


def _chats(n: int | None) -> str:
    n = n or 1
    return f"{n} chat{'s' if n != 1 else ''}"


def collect_rules(
    items: list[Item],
    similarity: float,
    private_words: list[str] | None = None,
    default_scope: str = "",
    notes: list[str] | None = None,
    scoped: bool = False,
) -> dict[tuple[str, str], list[Rule]]:
    """Ticked items per (scope, task): ranked by recurrence, near-duplicates merged.

    Banned phrases are pooled into one rule per group. Rules that set a parameter (a word limit, a sign-off, a
    spelling variant) are never blended: two ticked rules that set different values contradict each other, and
    `resolve_disputes` leaves both out of the skill.
    """
    closings = [  # every sign-off any candidate asks for, ticked or not: no shared example may end with one
        k
        for it in items
        for r in structured_rules(it.text)
        if r.kind == "signoff" and len(k := term_key(r.value).strip()) > 2 and (k := f" {k} ")
    ]
    retired = [  # a greeting or sign-off that a newer rule replaced: no example may still show it
        (r.kind, fold_value(r.value))
        for it in items
        if it.superseded
        for r in structured_rules(it.text)
        if r.kind in ("greeting", "signoff") and fold_value(r.value)
    ]

    def shows_retired(pair: tuple[str, str]) -> bool:
        for text in pair:
            flat = fold_value(text)
            for kind, v in retired:
                if (kind == "greeting" and (flat == v or flat.startswith(v + " "))) or (
                    kind == "signoff" and (flat == v or flat.endswith(" " + v))
                ):
                    return True
        return False

    groups: dict[tuple[str, str], list[tuple[int, Item]]] = {}
    for n, it in enumerate(items):
        if it.checked and it.text.strip():
            groups.setdefault((it.scope, it.task), []).append((n, it))
    out: dict[tuple[str, str], list[Rule]] = {}
    for key, members in groups.items():
        members.sort(key=lambda p: (-(p[1].seen or 0), p[0]))
        rules: list[Rule] = []
        toks: list[frozenset[str]] = []
        sigs: list[frozenset[str]] = []
        bans: dict[str, list] = {}
        ban_examples: list[tuple[str, str]] = []
        for _, it in members:
            ex = [(p.before, p.after) for p in it.examples]
            if retired:
                ex = [e for e in ex if not shows_retired(e)]
            if key[0] == default_scope and scoped:
                # the default-scope skill is loaded beside every business's skill and carries no examples: one
                # business's drafts would teach its greeting, sign-off or spelling to all the others
                ex = []
            elif key[0] == default_scope:
                ex = [
                    e
                    for e in ex
                    if not any(has_signoff(x) or ends_with_closing(x) for x in e)
                    and not any(mentions(term_key(x), sk) for x in e for sk in closings)
                ]
            if it.promoted and private_words:
                # a rule shared by several businesses must not show one business's names
                ex = [e for e in ex if not any(w.lower() in (e[0] + " " + e[1]).lower() for w in private_words)]
            found = structured_rules(it.text)
            if found and all(r.kind == "ban" for r in found):
                for r in found:
                    k = ban_key(r.value)
                    cur = bans.setdefault(k, [r.value, 0, it.first, it.last, False, True])
                    cur[1] = max(cur[1], it.seen or 1)
                    cur[4] = cur[4] or it.standing
                    cur[5] = cur[5] and it.seen is None
                    if it.first and cur[2]:
                        cur[2], cur[3] = min(cur[2], it.first), max(cur[3], it.last)
                    elif not it.first:
                        cur[2] = cur[3] = ""
                ban_examples += ex
                continue
            kind, group = kind_of(it.text)
            if kind == "signoff" and scoped and key[0] == default_scope:
                # a sign-off belongs to one business: from a chat that matched no scope it would end up in the
                # skill for every business, so it is left out (it stays in candidates.md)
                if notes is not None:
                    notes.append(f"left out of the {default_scope} skill (a sign-off belongs to one scope): {it.text}")
                continue
            t = canon_tokens(it.text)
            sig = distinguishers(it.text)
            dup = next(
                (i for i, o in enumerate(toks) if jaccard(t, o) >= similarity and sigs[i] == sig),
                None,
            )
            if dup is not None:
                if _dictated(rules[dup].text) and not _dictated(it.text):
                    rules[dup].text = _sentence(it.text)  # the same rule, written without spoken punctuation
                rules[dup].examples += ex
                rules[dup].standing = rules[dup].standing or it.standing
                rules[dup].scoped = rules[dup].scoped and it.scoped
                if it.first and rules[dup].first:
                    rules[dup].first = min(rules[dup].first, it.first)
                    rules[dup].last = max(rules[dup].last, it.last)
                continue
            toks.append(t)
            sigs.append(sig)
            rules.append(
                Rule(
                    _sentence(it.text),
                    it.seen,
                    ex,
                    kind,
                    group,
                    sources=it.sources,
                    first=it.first,
                    last=it.last,
                    standing=it.standing,
                    scoped=it.scoped,
                )
            )
        if bans:
            br = _ban_rule(bans)
            br.phrase_dates = {v[0]: (v[2], v[3]) for v in bans.values()}
            br.phrase_standing = {v[0]: v[4] for v in bans.values()}
            br.phrase_hand = {v[0]: v[5] for v in bans.values()}
            br.examples = ban_examples
            rules.append(br)
        rules.sort(key=lambda r: -(r.seen or 0))
        out[key] = rules
    if scoped:
        _drop_contradicting_examples(out, default_scope)
    return out


def _label(scope: str, task: str, r: Rule, newer: bool = False) -> str:
    where = f"{scope}, {task}" if task else scope
    seen = "hand-written" if r.seen is None else f"seen in {_chats(r.seen)}"
    when = f", {r.first if r.first == r.last else r.first + ' to ' + r.last}" if r.last else ""
    return f"'{r.text}' ({where}; {seen}{when}{', NEWER' if newer else ''}{': ' + r.sources if r.sources else ''})"


def _strictly_after(a: Rule, b: Rule) -> bool:
    return bool(a.first and b.last and a.first > b.last)


def item_disputes(items: list[Item], hold: bool = False, existing: list[str] | None = None) -> list[str]:
    """Contradictions among the ticked (or held) rules of one scope, as lines for the 'Conflicts to resolve'
    section of candidates.md: a different value of one group (spelling, a limit, a sign-off ...) or a word one rule
    bans and another asks for. With `hold`, every pre-ticked rule that is part of one is unticked and marked `held`."""
    out: list[str] = []
    listed: set[frozenset] = set()
    live = [it for it in items if (it.checked or it.held) and it.scope != UNSCOPED and it.text.strip()]
    for i, a in enumerate(live):
        for b in live[i + 1 :]:
            if a.scope != b.scope or not contradicts(a, b):
                continue
            if any(f"'{a.text}' (" in line and f"'{b.text}' (" in line for line in existing or []):
                if hold:
                    for x in (a, b):
                        if x.checked:
                            x.checked = False
                            x.held = True
                continue  # already listed, with the dates of every cluster it was found in
            newer_a = bool(a.last and b.last and (a.last, a.first) > (b.last, b.first))
            newer_b = bool(a.last and b.last and (b.last, b.first) > (a.last, a.first))
            msg = f"{item_label(a, newer_a)} contradicts {item_label(b, newer_b)}"
            if (pk := pair_key(a.scope, a, b)) not in listed:
                listed.add(pk)
                out.append(msg)
            if hold:
                for x in (a, b):
                    if x.checked:
                        x.checked = False
                        x.held = True
    return out


def resolve_disputes(
    groups: dict[tuple[str, str], list[Rule]],
    split_by_task: bool = False,
    notes: list[str] | None = None,
    left: list[str] | None = None,
) -> list[str]:
    """Leave out every ticked rule that contradicts another ticked rule of the same skill, and say which.

    A skill is read as a whole, so rules in different task sections of one scope count against each other
    (with `--split-by-task`, a general rule applies to every task and a task rule to its own); the exception is a
    limit, which only counts against a limit of the same kind of writing: an email section and a social post
    section each have their own word limit. Two rules contradict when they set different values of one
    group (spelling, person, formality, a limit, a greeting, a sign-off, a style) or when an opener ban names the
    greeting another rule asks for. When one is clearly newer and reliable (a standing change, or two or more chats)
    it stays and the older one goes; otherwise neither is kept and the returned lines name both, with the chats they
    came from. Two rules whose values differ only in case or punctuation ("Thanks, the team" and "Thanks the team")
    are one value: the one seen in more chats stays, and a note says which went."""
    out: list[str] = []
    listed: set[frozenset] = set()
    by_scope: dict[str, list[tuple[str, Rule, tuple[str, str]]]] = {}
    for (scope, task), rules in groups.items():
        for r in rules:
            if (dk := dispute_key(r.text)) is not None and dk[1] != "tone":
                by_scope.setdefault(scope, []).append((task, r, (dk[0], _fold_value(dk[1]))))
    dropped: set[int] = set()
    gone: set[int] = set()  # replaced by a newer rule that contradicts it

    def settle(scope: str, t1: str, r1: Rule, t2: str, r2: Rule) -> None:
        """Two rules that contradict each other: the newer reliable one stays, else both go and are listed."""
        for new, old, ot in ((r2, r1, t1), (r1, r2, t2)):
            if _strictly_after(new, old) and reliable(new):
                gone.add(id(old))
                if notes is not None:
                    notes.append(
                        f"dropped from {scope}/{ot} (replaced by the newer {new.text!r}, {new.first}"
                        f"{'' if new.first == new.last else ' to ' + new.last}; the older rule is from "
                        f"{old.first}{'' if old.first == old.last else ' to ' + old.last}): {old.text}"
                    )
                return
        dropped.update({id(r1), id(r2)})
        newer1 = bool(r1.last and r2.last and (r1.last, r1.first) > (r2.last, r2.first))
        newer2 = bool(r1.last and r2.last and (r2.last, r2.first) > (r1.last, r1.first))
        if (pk := pair_key(scope, r1, r2)) not in listed:
            listed.add(pk)
            out.append(f"{_label(scope, t1, r1, newer1)} contradicts {_label(scope, t2, r2, newer2)}")

    for scope, entries in by_scope.items():
        for i, (t1, r1, k1) in enumerate(entries):
            for t2, r2, k2 in entries[i + 1 :]:
                if k1[0] != k2[0] or id(r1) in gone or id(r2) in gone:
                    continue
                if id(r1) in dropped or id(r2) in dropped and k1[1] == k2[1]:
                    continue
                if split_by_task and t1 != t2 and "general" not in (t1, t2):
                    continue
                if limits_stand_apart(r1, t1, r2, t2, k1[0]):
                    continue  # a limit for emails and one for social posts do not contradict each other
                if k1[1] == k2[1]:
                    keep, lose, lt = (r1, r2, t2) if (r1.seen or 0) >= (r2.seen or 0) else (r2, r1, t1)
                    dropped.add(id(lose))
                    if notes is not None:
                        notes.append(
                            f"dropped from {scope}/{lt} (the same value as {keep.text!r}, seen in "
                            f"{_chats(keep.seen)} against {_chats(lose.seen)}): {lose.text}"
                        )
                    continue
                settle(scope, t1, r1, t2, r2)
    # an opener or closing ban against the greeting or sign-off it bans: the same axis, said the other way round
    plain: dict[str, list[tuple[str, Rule]]] = {}
    for (scope, task), rules in groups.items():
        plain.setdefault(scope, []).extend((task, r) for r in rules)
    for scope, entries in plain.items():
        bans = [(t, r) for t, r in entries if r.kind == "opener"]
        uses = [(t, r) for t, r in entries if r.kind in ("greeting", "signoff")]
        for tb, rb in bans:
            for tu, ru in uses:
                if id(rb) in dropped or id(ru) in dropped or id(rb) in gone or id(ru) in gone:
                    continue
                if split_by_task and tb != tu and "general" not in (tb, tu):
                    continue
                if opener_clash(rb.text, ru.text):
                    settle(scope, tb, rb, tu, ru)
    dropped |= gone
    _ban_versus_use(groups, dropped, out, notes, left)
    if left is not None:
        left += [r.text for rules in groups.values() for r in rules if id(r) in dropped]
    for key in list(groups):
        groups[key] = [r for r in groups[key] if id(r) not in dropped]
        if not groups[key]:
            del groups[key]
    return out


def _ban_versus_use(
    groups: dict[tuple[str, str], list[Rule]],
    dropped: set[int],
    out: list[str],
    notes: list[str] | None = None,
    left: list[str] | None = None,
) -> None:
    """A skill that bans a word and asks for it (a `Use 'X'`, a replacement, a sign-off or a greeting that holds it)
    is not shipped. When one is clearly newer it stays and the other goes; otherwise the word leaves the ban list, the
    rule that asks for it is left out, and the pair is listed."""
    by_scope: dict[str, list[tuple[str, Rule]]] = {}
    for (scope, task), rules in groups.items():
        for r in rules:
            if id(r) not in dropped:
                by_scope.setdefault(scope, []).append((task, r))
    for scope, entries in by_scope.items():
        bans = [(t, r) for t, r in entries if r.kind == "ban" and r.phrases]
        removed: set[str] = set()
        for tu, ur in entries:
            if ur.kind == "ban" or id(ur) in dropped:
                continue
            for tb, br in bans:
                for phrase, n_seen in list(br.phrases):
                    key = term_key(phrase)
                    if len(key.strip()) <= 2 or phrase in removed or id(ur) in dropped:
                        continue
                    if not any(phrase_in(u, phrase) for u in term_use(ur.text)[1]):
                        continue
                    pf, pl = br.phrase_dates.get(phrase, (br.first, br.last))
                    ban = Rule(
                        f"Never use {phrase!r}.",
                        None if br.phrase_hand.get(phrase) else n_seen,
                        first=pf,
                        last=pl,
                        standing=br.phrase_standing.get(phrase, False),
                    )
                    if _strictly_after(ur, ban) and reliable(ur):  # asked for after it was banned: the ban goes
                        removed.add(phrase)
                        if notes is not None:
                            notes.append(
                                f"left out of {scope}: the ban on {phrase!r} (from {pf}"
                                f"{'' if pf == pl else ' to ' + pl}), replaced by the newer {ur.text!r} ({ur.first})"
                            )
                    elif _strictly_after(ban, ur) and reliable(ban):  # banned after it was asked for: the request goes
                        dropped.add(id(ur))
                        if notes is not None:
                            notes.append(
                                f"left out of {scope}: {ur.text!r} ({ur.first}), replaced by the newer ban on {phrase!r}"
                            )
                    else:
                        dropped.add(id(ur))
                        removed.add(phrase)
                        msg = f"{_label(scope, tb, ban)} contradicts {_label(scope, tu, ur)}"
                        if msg not in out:
                            out.append(msg)
        if not removed:
            continue
        for _t, br in bans:
            kept = [(p, n) for p, n in br.phrases if p not in removed]
            if left is not None:
                left += [f"Never use {p!r}." for p, _ in br.phrases if p in removed]
            if not kept:
                dropped.add(id(br))
                continue
            rebuilt = _ban_rule({p: [p, n] for p, n in kept})
            br.phrase_dates = {p: d for p, d in br.phrase_dates.items() if p in dict(kept)}
            br.phrase_standing = {p: d for p, d in br.phrase_standing.items() if p in dict(kept)}
            br.phrase_hand = {p: d for p, d in br.phrase_hand.items() if p in dict(kept)}
            br.text, br.seen, br.phrases = rebuilt.text, rebuilt.seen, rebuilt.phrases


_BANNED_IN_RULE = re.compile(r"'([^']+)'")


def _drop_contradicting_examples(out: dict[tuple[str, str], list[Rule]], default_scope: str) -> None:
    """An example whose "Write" text breaks a rule of the shared skill would teach what that skill forbids: a
    question mark under "no rhetorical questions", or a banned phrase."""
    shared = [r for (scope, _), rules in out.items() if scope == default_scope for r in rules]
    no_questions = any("rhetorical questions" in r.text.lower() for r in shared)
    banned = [
        b.lower()
        for r in shared
        if r.kind == "ban" or r.text.startswith("Never use")
        for b in _BANNED_IN_RULE.findall(r.text)
    ]
    if not no_questions and not banned:
        return
    for (scope, _), rules in out.items():
        if scope == default_scope:
            continue
        for r in rules:
            r.examples = [
                e
                for e in r.examples
                if not (no_questions and "?" in e[1]) and not any(b in e[1].lower() for b in banned)
            ]


_WE = re.compile(r"\b(?:we|we're|we've|we'll|our|ours|us)\b", re.I)
_I = re.compile(r"\b(?:i|i'm|i've|i'll|my|mine|me)\b", re.I)
_GREETS = re.compile(
    r"^\s*(?:hello|hi|hey|hiya|dear|good\s+(?:morning|afternoon|evening)|morning|evening|howdy)\b", re.I
)


def _fit_examples(rules: list[Rule], examples: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Examples that predate a newer person rule teach the retired value ("We picked ..." beside "I, not we"): they are
    left out of the skill (a retired greeting is handled where the greeting rule is superseded)."""
    singular = plural = False
    for r in rules:
        for st in structured_rules(r.text):
            if st.kind == "person":
                singular = singular or "singular" in st.text
                plural = plural or "plural" in st.text
    out = []
    for before, after in examples:
        if singular and _WE.search(after) or plural and _I.search(after):
            continue
        out.append((before, after))
    return out


def _clean(t: str) -> str:
    return " ".join(t.replace("<", "").replace(">", "").split())


TASK_NOUN = {
    "email": "emails",
    "social": "social posts",
    "code": "commit messages and code comments",
    "docs": "documents",
}


def description_for(scope: str, task: str, cfg: Config, tasks: list[str] | None = None) -> str:
    """What the skill does and when to use it, in at most MAX_DESCRIPTION characters.

    `task` names a single-task skill (--split-by-task); `tasks` lists the task types a per-scope skill
    covers. Scope keywords help Claude notice the right skill, but they are published in the description,
    so a keyword that redaction would change (a listed name, an email, ...) is left out.
    """
    default = scope == cfg.default_scope
    if scope == UNSCOPED and cfg.scopes:
        what = "Style rules learned from the user's own corrections in chats that matched none of their businesses."
        return _clean(f"{what} Use only when none of the businesses applies.")[:MAX_DESCRIPTION]
    scope_c = _clean(redact(scope, cfg.redact_names))
    if tasks is None:
        label = TASK_LABEL.get(task, task.capitalize())
        use = TASK_USE.get(task, f"writing {task} content")
        if default:
            d = f"{label} style rules learned from the user's own corrections. Use when {use}, for any business or topic."
            return _clean(d)[:MAX_DESCRIPTION]
        head = (
            f"{label} style rules for {scope_c}, learned from the user's own corrections. Use when {use} for {scope_c}"
        )
    else:
        nouns = [TASK_NOUN[t] for t in tasks if t in TASK_NOUN]
        uses = (", ".join(nouns[:-1]) + " or " + nouns[-1] if len(nouns) > 1 else nouns[0]) if nouns else ""
        if not uses:
            uses = "any text"
        elif "general" in tasks:
            uses = f"{uses} or other text"
        if default:
            d = f"Style rules learned from the user's own corrections. Use when writing {uses}, for any business or topic."
            return _clean(d)[:MAX_DESCRIPTION]
        head = (
            f"Style rules for {scope_c}, learned from the user's own corrections. Use when writing {uses} for {scope_c}"
        )
    kws = [k for k in map(_clean, cfg.scopes.get(scope, [])) if k and redact(k, cfg.redact_names) == k]
    chosen: list[str] = []
    for k in kws:
        if len(head) + len(" (mentions: " + ", ".join([*chosen, k]) + ").") <= MAX_DESCRIPTION:
            chosen.append(k)
    d = head + (f" (mentions: {', '.join(chosen)})." if chosen else ".")
    if len(d) > MAX_DESCRIPTION:
        d = d[: MAX_DESCRIPTION - 3].rsplit(" ", 1)[0] + "..."
    return d


def _section_title(task: str, first: bool, single: bool) -> str:
    """A rule that came from one kind of writing stays under that heading, even when it is the only section."""
    if task == "general":
        return "Rules" if single or first else "General rules"
    return f"{TASK_LABEL.get(task, task.capitalize())} rules"


def render_skill(plan: SkillPlan, cfg: Config, examples: bool = True) -> str:
    per_scope = plan.task == ""
    desc = (
        description_for(plan.scope, "", cfg, [t for t, _ in plan.sections])
        if per_scope
        else description_for(plan.scope, plan.task, cfg)
    )
    title = f"Style: {plan.scope}" if per_scope else f"{TASK_LABEL.get(plan.task, plan.task)} style: {plan.scope}"
    lines = [
        "---",
        f"name: {plan.name}",
        f"description: {json.dumps(desc, ensure_ascii=False)}",
        "---",
        PLACEHOLDER.rstrip("\n"),
        "",
        f"# {title}",
        "",
        "These rules come from corrections the user made again and again. Apply every rule in every draft, "
        "without announcing that you are doing so."
        + (
            " A section named after a kind of writing applies only to that kind of writing."
            if len(plan.sections) > 1
            else ""
        ),
    ]
    for n, (task, rules) in enumerate(plan.sections):
        lines += ["", f"## {_section_title(task, n == 0, len(plan.sections) == 1)}", ""]
        lines += [f"{i}. {r.text}" for i, r in enumerate(rules, 1)]
    shown = _fit_examples(plan.rules, list(dict.fromkeys(e for r in plan.rules for e in r.examples)))
    shown = shown[:MAX_EXAMPLES] if examples else []
    if shown:
        lines += ["", "## Instead of / Write", ""]
        for before, after in shown:
            lines += [f"- Instead of: {before}", f"  Write: {after}"]
    seen = [str(r.seen) if r.seen is not None else "hand-written" for r in plan.rules]
    note = (
        f"Built by tonebank {__version__} from {len(plan.rules)} accepted rule{'s' if len(plan.rules) != 1 else ''}. "
        f"This note is counts only: conversations in which each rule was corrected, in rule order: {', '.join(seen)}."
    )
    if shown:
        note += (
            " The examples above are redacted excerpts from your own chats. Redaction is pattern-based and "
            "misses names you did not list, so read them before you share this skill."
        )
    lines += ["", "## Source note", "", note]
    return stamp("\n".join(lines) + "\n")


def render_style(plans: list[SkillPlan]) -> str:
    lines = [
        PLACEHOLDER.rstrip("\n"),
        "# Style rules",
        "",
        "Paste this into your Project instructions (claude.ai) or CLAUDE.md. Rebuild with `tonebank build`.",
        "",
    ]
    for scope in dict.fromkeys(p.scope for p in plans):
        lines += [f"## {scope}", ""]
        for p in (p for p in plans if p.scope == scope):
            for task, rules in p.sections:
                lines += [f"### {TASK_LABEL.get(task, task)}", ""]
                lines += [f"{i}. {r.text}" for i, r in enumerate(rules, 1)]
                lines.append("")
    return stamp("\n".join(lines).rstrip() + "\n")


def render_zip(name: str, skill_md: str) -> bytes:
    """A claude.ai-uploadable archive: the skill folder is the top level, SKILL.md inside it.

    Layout per https://claude.com/docs/skills/how-to.md ("Package your skill"). Fixed timestamps and
    no compression make the bytes identical from run to run.
    """
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zf:
        info = zipfile.ZipInfo(f"{name}/SKILL.md", date_time=(2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_STORED
        info.external_attr = 0o644 << 16
        zf.writestr(info, skill_md.encode("utf-8"))
    return buf.getvalue()


def zip_is_ours_and_unedited(path: Path) -> bool:
    try:
        with zipfile.ZipFile(path) as zf:
            names = zf.namelist()  # exactly the one entry we write; anything added means the user changed it
            return len(names) == 1 and names[0].endswith("/SKILL.md") and is_unedited(zf.read(names[0]).decode("utf-8"))
    except (zipfile.BadZipFile, OSError, UnicodeDecodeError, KeyError):
        return False


def scope_skill_name(scope: str) -> str:
    return f"{slug(scope, 58)}-style"


def _guard_default_scope(
    groups: dict[tuple[str, str], list[Rule]], default_scope: str, notes: list[str] | None
) -> None:
    """With scopes configured, the default-scope skill is for rules that hold for every business. A ticked rule
    there (moved by hand, or from an older candidates.md) is left out when it is a greeting, a sign-off or an
    opener, or when another scope's ticked rule sets a different value of the same kind (spelling, person,
    a limit, formality)."""
    others: dict[str, list[tuple[str, str]]] = {}  # conflict group -> [(value, "scope: rule")]
    for (scope, _task), rules in groups.items():
        if scope in (default_scope, UNSCOPED):
            continue
        for r in rules:
            if (ck := conflict_key(r.text)) is not None:
                others.setdefault(ck[0], []).append((ck[1], f"{scope}: {r.text}"))
    for key in [k for k in groups if k[0] == default_scope]:
        keep: list[Rule] = []
        for r in groups[key]:
            ck = conflict_key(r.text)
            clash = None
            if ck:
                rivals = [(v, o) for v, o in others.get(ck[0], []) if v != ck[1] and v != "tone"]
                if (
                    ck[1] != "tone" or len({v for v, _ in rivals}) >= 2
                ):  # "too long" only clashes with disagreeing limits
                    clash = rivals[0][1] if rivals else None
            if r.kind in ("signoff", "greeting", "opener"):
                note = f"left out of the {default_scope} skill (a greeting or sign-off belongs to one scope): {r.text}"
            elif clash is not None:
                note = f"left out of the {default_scope} skill (another scope says '{clash}'): {r.text}"
            else:
                keep.append(r)
                continue
            if notes is not None:
                notes.append(note)
        groups[key] = keep
    for key in [k for k, v in groups.items() if not v]:
        del groups[key]


def plan_build(
    items: list[Item],
    cfg: Config,
    skills_dir: Path,
    polish: Callable[[str, list[str]], list[str]] | None = None,
    split_by_task: bool = False,
    notes: list[str] | None = None,
    disputes: list[str] | None = None,
    left: list[str] | None = None,
) -> list[SkillPlan]:
    private = sorted({k for kws in cfg.scopes.values() for k in kws} | set(cfg.scopes))
    groups = collect_rules(items, cfg.similarity, private, cfg.default_scope, notes, bool(cfg.scopes))
    if cfg.scopes:
        _guard_default_scope(groups, cfg.default_scope, notes)
    found = resolve_disputes(groups, split_by_task, notes, left)
    groups = {k: kept for k, rules in groups.items() if (kept := [r for r in rules if not is_lift(r.text)])}
    if disputes is not None:
        disputes += found
    order = cfg.scope_order()

    def scope_key(scope: str) -> tuple[int, str]:
        return (order.index(scope) if scope in order else len(order), scope)

    plans: list[SkillPlan] = []
    names: dict[str, tuple[str, str]] = {}

    def add(name: str, scope: str, task: str, sections: list[tuple[str, list[Rule]]]) -> None:
        if name in names:
            raise UserError(
                f"scopes/tasks {names[name]} and {(scope, task)} both become the skill name '{name}'; rename one"
            )
        names[name] = (scope, task)
        plan = SkillPlan(name, scope, task, sections, skills_dir / name / "SKILL.md")
        if polish:
            free = [r for r in plan.rules if r.kind == "free"]
            new = polish(name, [r.text for r in free])
            for r, t in zip(free, new, strict=False):
                r.text = _sentence(t)
        plans.append(plan)

    if split_by_task:
        for (scope, task), rules in sorted(groups.items(), key=lambda kv: (scope_key(kv[0][0]), kv[0][1])):
            add(skill_name(scope, task), scope, task, [(task, rules)])
        return plans
    by_scope: dict[str, dict[str, list[Rule]]] = {}
    for (scope, task), rules in groups.items():
        by_scope.setdefault(scope, {})[task] = rules
    for scope in sorted(by_scope, key=scope_key):
        tasks = by_scope[scope]
        bans: dict[str, list] = {}
        for rules in tasks.values():  # banned phrases are not tied to a kind of writing: pool them
            for r in rules:
                for ph, n in r.phrases:
                    cur = bans.setdefault(ban_key(ph), [ph, 0])
                    cur[1] = max(cur[1], n)
        examples = [e for rules in tasks.values() for r in rules if r.kind == "ban" for e in r.examples]
        sections: dict[str, list[Rule]] = {t: [r for r in rules if r.kind != "ban"] for t, rules in tasks.items()}
        if bans:
            br = _ban_rule(bans)
            br.examples = examples
            sections.setdefault("general", []).append(br)
            sections["general"].sort(key=lambda r: -(r.seen or 0))
        ordered = [(t, sections[t]) for t in dict.fromkeys(["general", *TASKS]) if sections.get(t)]
        ordered += [(t, rs) for t, rs in sections.items() if t not in {x for x, _ in ordered} and rs]
        add(scope_skill_name(scope), scope, "", ordered)
    return plans


def _bans_of(rule: Rule) -> list[str]:
    if rule.kind == "ban" and rule.phrases:
        return [p for p, _ in rule.phrases]
    return ban_list_phrases(rule.text) or list(term_use(rule.text)[0])


def find_clashes(
    plans: list[SkillPlan],
    default_scope: str,
    examples: bool = True,
    drafts: dict[str, list[str]] | None = None,
    edges: dict[str, list[tuple[str, str]]] | None = None,
) -> list[str]:
    """Words one rule bans and another asks for, in the rules Claude would read together.

    A skill is read together with the default-scope skill, so the rules that count for a skill are its own and the
    shared ones. A ban against a replacement's target, a sign-off or greeting, or a quoted "use X" is a clash, and so
    is a worked example whose "Write" text contains a banned word. With `drafts` (the accepted drafts that harvest
    kept, per scope), a ban in the shared skill that appears in any scope's accepted drafts is a clash too."""
    shared = [p for p in plans if p.scope == default_scope]
    out: list[str] = []
    for p in plans:
        group = [p] if p.scope == default_scope else [p, *shared]
        for banner in group:
            for br in banner.rules:
                for phrase in _bans_of(br):
                    key = term_key(phrase)
                    if len(key.strip()) <= 2:
                        continue
                    for user in group:
                        for ur in user.rules:
                            if ur is not br and any(phrase_in(u, phrase) for u in term_use(ur.text)[1]):
                                msg = (
                                    f"'{phrase}' is banned in {banner.name} but asked for in {user.name} "
                                    f"({ur.text}); {p.name} reads both"
                                )
                                if msg not in out:
                                    out.append(msg)
                    if examples:
                        for user in group:
                            shown = list(dict.fromkeys(e for r in user.rules for e in r.examples))[:MAX_EXAMPLES]
                            if any(phrase_in(after, phrase) for _, after in shown):
                                msg = (
                                    f"'{phrase}' is banned in {banner.name} but an example in {user.name} writes it; "
                                    f"{p.name} reads both"
                                )
                                if msg not in out:
                                    out.append(msg)
            if examples:  # an opener or closing ban is about the first or last line of an example, not its middle
                for br in banner.rules:
                    for verb, phrase in opener_bans(br.text):
                        for user in group:
                            shown = list(dict.fromkeys(e for r in user.rules for e in r.examples))[:MAX_EXAMPLES]
                            if any(breaks_opener(verb, after, phrase) for _, after in shown):
                                msg = (
                                    f"'{phrase}' is banned as {'a closing' if verb == 'end with' else 'an opener'} "
                                    f"in {banner.name} but an example in {user.name} does it; {p.name} reads both"
                                )
                                if msg not in out:
                                    out.append(msg)
    if edges:
        for p in shared:
            for br in p.rules:
                for verb, phrase in opener_bans(br.text):
                    for sc, pairs in edges.items():
                        if sc == p.scope:
                            continue
                        if any(breaks_opener(verb, cl if verb == "end with" else op, phrase) for op, cl in pairs):
                            msg = f"'{phrase}' is banned as an opener in {p.name} but accepted drafts in {sc} do it"
                            if msg not in out:
                                out.append(msg)
    if drafts:
        blobs = {sc: " ".join(texts) for sc, texts in drafts.items()}  # already in `term_key` form
        for p in shared:
            for br in p.rules:
                for phrase in _bans_of(br):
                    key = term_key(phrase)
                    if len(key.strip()) <= 2:
                        continue
                    for sc, blob in blobs.items():
                        if sc == p.scope:
                            continue  # a skill's own accepted drafts predate the ban: that is why it was written
                        if key in blob:
                            msg = f"'{phrase}' is banned in {p.name} but accepted drafts in {sc} use it"
                            if msg not in out:
                                out.append(msg)
    return out


def save_drafts(
    path: Path, drafts: dict[str, list[str]], edges: dict[str, list[tuple[str, str]]] | None = None
) -> None:
    """Keep the words of every accepted draft (redacted, folded to the form `term_key` compares) next to
    candidates.md, so `build` can warn about a banned word that accepted drafts use. Holds only your own chats."""
    kept: dict[str, list[str]] = {}
    for scope, texts in drafts.items():
        total = 0
        for t in dict.fromkeys(k for k in texts if k):
            if total + len(t) > MAX_SCOPE_CHARS:
                break
            kept.setdefault(scope, []).append(t)
            total += len(t)
    kept_edges = {sc: [list(e) for e in dict.fromkeys(pairs)][:2000] for sc, pairs in (edges or {}).items() if pairs}
    atomic_write(path, json.dumps({"version": 1, "scopes": kept, "edges": kept_edges}, ensure_ascii=False))


def load_drafts(path: Path) -> dict[str, list[str]] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {str(k): [str(x) for x in v] for k, v in data["scopes"].items()}
    except (ValueError, OSError, KeyError, TypeError, AttributeError):
        return None


def load_edges(path: Path) -> dict[str, list[tuple[str, str]]] | None:
    """The opening and closing of every accepted draft, as `save_drafts` wrote them (None when there are none)."""
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {str(k): [(str(a), str(b)) for a, b in v] for k, v in data.get("edges", {}).items()} or None
    except (ValueError, OSError, KeyError, TypeError, AttributeError):
        return None


def load_state(out_dir: Path) -> dict:
    p = out_dir / STATE_FILE
    if not p.is_file():
        return {"build": 0, "skills": {}}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError
    except (ValueError, OSError):
        raise UserError(f"{p} is damaged; delete it to start a fresh build history") from None
    data.setdefault("build", 0)
    data.setdefault("skills", {})
    return data


def _diff_lines(old_skills: dict, plans: list[SkillPlan]) -> list[str]:
    lines: list[str] = []
    now = {p.name: p for p in plans}
    for name, p in now.items():
        new_rules = [r.text for r in p.rules]
        if name not in old_skills:
            lines.append(f"- new skill {name} ({len(new_rules)} rule{'s' if len(new_rules) != 1 else ''})")
            lines += [f"  - added: {r}" for r in new_rules]
            continue
        old_rules = old_skills[name].get("rules", [])
        added = [r for r in new_rules if r not in old_rules]
        gone = [r for r in old_rules if r not in new_rules]
        if added or gone:
            lines.append(f"- {name}: +{len(added)} / -{len(gone)} rules")
            lines += [f"  - added: {r}" for r in added]
            lines += [f"  - removed: {r}" for r in gone]
    for name in old_skills:
        if name not in now:
            lines.append(f"- retired skill {name}")
    return lines


def _read(path: Path) -> str | bytes:
    return path.read_bytes() if path.suffix == ".zip" else path.read_text(encoding="utf-8")


def _may_overwrite(path: Path) -> bool:
    """A file is ours to regenerate only if it carries a stamp that still verifies (or is a zip of one)."""
    if path.suffix == ".zip":
        return zip_is_ours_and_unedited(path)
    try:
        return is_unedited(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return False


def build(
    items: list[Item],
    cfg: Config,
    out_dir: Path,
    skills_dir: Path,
    *,
    force: bool = False,
    prune: bool = False,
    dry_run: bool = False,
    today: str = "",
    polish: Callable[[str, list[str]], list[str]] | None = None,
    examples: bool = True,
    zips: bool = True,
    split_by_task: bool = False,
    unplaced: list[str] | None = None,
    drafts: dict[str, list[str]] | None = None,
    edges: dict[str, list[tuple[str, str]]] | None = None,
) -> BuildReport:
    notes: list[str] = []
    disputes: list[str] = []
    left: list[str] = []
    plans = plan_build(items, cfg, skills_dir, polish, split_by_task, notes, disputes, left)
    report = BuildReport(dry_run=dry_run, skills=[p.name for p in plans], notes=notes, disputes=disputes, left_out=left)
    report.unplaced = list(unplaced or [])
    report.clashes = find_clashes(plans, cfg.default_scope, examples, drafts, edges)
    if drafts is None and any(p.scope == cfg.default_scope and any(r.kind == "ban" for r in p.rules) for p in plans):
        report.skipped.append(
            f"no {DRAFTS_FILE} beside candidates.md (harvest writes it), so bans in {cfg.default_scope} were not "
            "checked against your accepted drafts"
        )
    if not plans:
        if disputes or report.unplaced or notes:
            return report  # every ticked rule was left out: nothing to write, and the caller says why and exits 1
        raise UserError("no accepted rules: tick at least one `- [x]` in candidates.md first")
    state = load_state(out_dir)
    old_skills: dict = state["skills"]

    desired: dict[Path, str | bytes] = {}
    for p in plans:
        text = render_skill(p, cfg, examples)
        desired[p.path] = text
        if zips:
            desired[out_dir / ZIP_DIR / f"{p.name}.zip"] = render_zip(p.name, text)
    desired[out_dir / "STYLE.md"] = render_style(plans)

    # changelog entry (only when the set of rules changed)
    retired_names = [n for n in old_skills if n not in {p.name for p in plans}]
    changes = _diff_lines(old_skills, plans)
    report.changes = changes
    if changes:
        cl_path = out_dir / CHANGELOG
        entry = f"## Build {int(state['build']) + 1} - {today}\n\n" + "\n".join(changes) + "\n"
        if disputes:
            entry += "\nConflicts to resolve (neither rule is in the skill):\n\n"
            entry += "\n".join(f"- {d}" for d in disputes) + "\n"
        if notes:
            entry += "\nTicked rules left out:\n\n" + "\n".join(f"- {n}" for n in notes) + "\n"
        prev = ""
        if cl_path.is_file():
            try:
                prev = after_stamp(cl_path.read_text(encoding="utf-8")).lstrip("\n")
            except (OSError, UnicodeDecodeError):
                prev = ""  # unreadable: the conflict check below will refuse to overwrite it
        desired[cl_path] = stamp(CHANGELOG_HEAD + entry + ("\n" + prev if prev.strip() else ""))

    # conflicts: never overwrite a file that is not ours, or that you have edited since we wrote it
    for path, content in desired.items():
        if path.is_file() and _read(path) != content and not _may_overwrite(path) and not force:
            report.conflicts.append(str(path))
    if report.conflicts:
        return report  # caller prints and exits non-zero; nothing has been written

    for path, content in desired.items():
        if path.is_file() and _read(path) == content:
            report.unchanged.append(str(path))
            continue
        report.written.append(str(path))
        if not dry_run:
            atomic_write(path, content)
            if path.name == "SKILL.md":
                problems = validate_skill(path)
                if problems:  # a bug in tonebank, not a user error
                    raise RuntimeError(f"generated invalid skill {path}: {'; '.join(problems)}")

    # retired skills: only delete files we wrote and you have not touched, and only with --prune
    retired_state: dict = dict(state.get("retired", {}))
    for name in retired_names:
        retired_state[name] = {"path": old_skills[name].get("path", "")}
    retired_state = {n: v for n, v in retired_state.items() if n not in {p.name for p in plans}}
    for name, info in list(retired_state.items()):
        p = Path(info.get("path", ""))
        if not p.is_file() or skills_dir not in p.parents:
            retired_state.pop(name, None)
            continue
        if prune and _may_overwrite(p):
            victims = [p]
            z = out_dir / ZIP_DIR / f"{name}.zip"
            if z.is_file() and zip_is_ours_and_unedited(z):
                victims.append(z)
            report.removed += [str(v) for v in victims]
            if not dry_run:
                for v in victims:
                    v.unlink()
                with contextlib.suppress(OSError):
                    p.parent.rmdir()
                retired_state.pop(name, None)
        else:
            report.retired.append(str(p))

    if not dry_run and (report.written or report.removed or retired_state != state.get("retired", {})):
        new_state = {
            "build": int(state["build"]) + (1 if changes else 0),
            "retired": retired_state,
            "skills": {
                p.name: {"scope": p.scope, "task": p.task, "rules": [r.text for r in p.rules], "path": str(p.path)}
                for p in plans
            },
        }
        atomic_write(out_dir / STATE_FILE, json.dumps(new_state, indent=2, sort_keys=True) + "\n")
    return report
