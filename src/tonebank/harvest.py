"""Harvest: conversations in, every sentence you wrote out, filed by scope and in time order.

harvest does not read for rules and drops nothing. It lists. For each scope it writes every sentence the user wrote
(every message you wrote, the first message of a chat and each one after it), so that nothing depends on a guess about what looks like a rule. Greetings, thanks, sign-offs and replies
such as "Yes." are listed like any other sentence, because a line like "Hi all," can itself be the rule. A coding
agent, or you, reads the list and picks out the rules (see AGENTS.md or `tonebank guide`).

Two things are collapsed, and nothing else: the same message read twice (it is in two export files, or a resumed
Claude Code session repeats it, and it has the same id) is one occurrence, and sentences that are exact duplicates
(same characters, white space aside) in one scope share one line that carries a count and every date.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .classify import assign_scope
from .config import Config
from .errors import UserError
from .guess import topic_guess
from .models import Conversation, Line, longest_copies
from .parsers import parse_ts
from .redact import compile_names, mark_names, redact, redact_cut, redact_patterns, unmark_names

_SPLIT = re.compile(r"(?<=[.!?])\s+|[\n\r\v\f\x85\u2028\u2029]+")
_LIST_MARK = re.compile(r"^(?:\d{1,3}[.)]|[a-z][.)]|[-*•])$")
_ABBREV = re.compile(r"(?:\b(?:e\.g|i\.e|mr|mrs|ms|dr|vs|approx|st)\.)$", re.I)
CHUNK = 8000


@dataclass
class HarvestResult:
    conversations: int = 0
    by_source: dict[str, int] = field(default_factory=dict)
    sentences: int = 0  # every sentence found, before duplicates are collapsed
    skipped_undated: int = 0
    skipped_scope: int = 0
    warnings: list[str] = field(default_factory=list)
    lines: list[Line] = field(default_factory=list)

    @property
    def scopes(self) -> int:
        return len({ln.scope for ln in self.lines})

    def stats(self) -> dict[str, int]:
        return {
            "conversations": self.conversations,
            "claude_ai": self.by_source.get("claude.ai", 0),
            "claude_code": self.by_source.get("claude-code", 0),
            "transcripts": self.by_source.get("transcript", 0),
            "sentences": self.sentences,
            "lines": len(self.lines),
        }


def parse_since(value: str) -> datetime:
    dt = parse_ts(value.strip() if value else value)
    if dt is None:
        raise UserError(f"--since: cannot read '{value}' as a date (use YYYY-MM-DD)")
    return dt


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def sentence_spans(raw: str) -> list[tuple[int, int]]:
    """Where each sentence of `raw` starts and ends: cut after . ! ? and at line breaks, never edited. A bare list
    number ("1.") or bullet joins the sentence after it, and a full stop after "e.g.", "Mr." and similar does not cut.
    Every character of `raw` that is not white space lies in exactly one span."""
    pieces: list[tuple[int, int]] = []
    pos = 0
    for m in _SPLIT.finditer(raw):
        if raw[pos : m.start()].strip():
            pieces.append((pos, m.start()))
        pos = m.end()
    if raw[pos:].strip():
        pieces.append((pos, len(raw)))
    out: list[tuple[int, int]] = []
    glue = False
    for a, b in pieces:
        if glue and out:
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
        text = raw[a:b].strip()
        glue = bool(_LIST_MARK.match(text) or _ABBREV.search(text))
    return out


def _redact(text: str, names) -> str:  # noqa: ANN001
    """Redact text of any length. White space is left as it is (a no-break space inside an amount, a line break inside
    a name). The listed names are found in the whole text; the other patterns run on long text in chunks that end at
    white space, and each join is checked again."""
    if len(text) <= CHUNK:
        return redact(text, names)
    marked = mark_names(text, names)
    out = ""
    pos = 0
    while pos < len(marked):
        end = min(len(marked), pos + CHUNK)
        if end < len(marked):
            cut = end
            while cut > pos and not marked[cut - 1].isspace():
                cut -= 1
            end = cut if cut > pos else end
        part = redact_patterns(marked[pos:end])
        if out:
            # the words on both sides of the join together, from white space to white space
            a, b = max(0, len(out) - 200), min(len(part), 200)
            while a > 0 and not out[a - 1].isspace():
                a -= 1
            while b < len(part) and not part[b].isspace():
                b += 1
            part = redact_patterns(out[a:] + part[:b]) + part[b:]
            out = out[:a]
        out += part
        pos = end
    return unmark_names(out)


def _title_of(conv: Conversation, names) -> str:  # noqa: ANN001
    """The chat title as listed: the whole title redacted first, then cut, so no half of a secret survives the cut."""
    if conv.title_full:
        return redact_cut(conv.title_full, conv.title_limit, names) + (
            " " + line_key(_redact(conv.title_suffix, names)) if conv.title_suffix else ""
        )
    return line_key(_redact(conv.title, names))


def _utc(t: datetime) -> datetime:
    return t.astimezone(timezone.utc).replace(tzinfo=None) if t.tzinfo else t


def _timed(conv: Conversation, i: int, step: int) -> datetime | None:
    """The time of the nearest message with a time of its own, looking back (step -1) or forward (step 1) from i."""
    j = i + step
    while 0 <= j < len(conv.turns):
        if conv.turns[j].ts is not None:
            return _utc(conv.turns[j].ts)  # type: ignore[arg-type]
        j += step
    return None


def message_stamp(conv: Conversation, i: int) -> tuple[datetime | None, bool]:
    """When the message was written (UTC) and whether that is an estimate. A message with a time of its own has it.
    One without takes the time of the message before it in the same chat (so it keeps its place in the chat's own
    order), else the chat's creation time, else the time of the message after it; None when none is known."""
    own = conv.turns[i].ts
    if own is not None:
        return _utc(own), False
    est = _timed(conv, i, -1)
    if est is None and conv.created is not None:
        est = _utc(conv.created)
    if est is None:
        est = _timed(conv, i, 1)
    return est, True


def window_stamp(conv: Conversation, i: int) -> datetime | None:
    """The time `--since` judges a message by: its own, or for a message without one the latest of the times around
    it, so that it is not dropped while a neighbour inside the window is kept."""
    own = conv.turns[i].ts
    if own is not None:
        return _utc(own)
    around = [t for t in (_timed(conv, i, -1), _timed(conv, i, 1), _utc(conv.created) if conv.created else None) if t]
    return max(around) if around else None


def message_date(conv: Conversation, i: int) -> str:
    """The day (UTC) the user wrote the message, with " (estimated)" after it when the message has no time of its own
    and the day comes from the messages around it or the chat; "" when no time is known."""
    stamp, estimated = message_stamp(conv, i)
    if stamp is None:
        return ""
    return stamp.strftime("%Y-%m-%d") + (" (estimated)" if estimated else "")


def line_key(text: str) -> str:
    """What makes two sentences exact duplicates: the same characters, white space aside."""
    return " ".join(text.split())


def line_id(scope: str, key: str, taken: set[str] | None = None) -> str:
    """Eight hex digits from the scope and the sentence alone: the same on every run, whatever else is in the export."""
    n = 0
    while True:
        h = hashlib.sha1(f"{scope}|{key}|{n}".encode()).hexdigest()[:8] if n else None
        h = h or hashlib.sha1(f"{scope}|{key}".encode()).hexdigest()[:8]
        if taken is None or h not in taken:
            return h
        n += 1


def _when(stamp: datetime | None, conv_id: str, conv_no: int, turn: int, pos: int) -> tuple:
    if stamp is None:
        return (1, "", conv_id, conv_no, turn, pos)  # undated: by chat id (path), not by the order sources were given
    return (0, stamp.isoformat(), conv_id, conv_no, turn, pos)


def harvest(
    convs: list[Conversation],
    cfg: Config,
    since: datetime | None = None,
    scopes: list[str] | None = None,
    keep_all: bool = False,  # noqa: ARG001 - kept so that `--keep-all` still works; harvest no longer drops anything
) -> HarvestResult:
    res = HarvestResult()
    names = compile_names(cfg.redact_names)
    if scopes:
        unknown = [s for s in scopes if s not in cfg.scope_order()]
        if unknown:
            raise UserError(f"--scope: unknown scope {', '.join(unknown)} (available: {', '.join(cfg.scope_order())})")
    since_utc = _utc(since) if since is not None else None
    seen_convs: set[str] = set()
    counted: set[str] = set()
    # scope -> key -> ident -> (when, date, title)
    found: dict[str, dict[str, dict[tuple, tuple[tuple, str, str]]]] = {}
    # copies of one chat (snapshots in one or several exports) all go to the scope of the fullest copy
    scope_of = {c.id: assign_scope(c, cfg) for c in longest_copies(convs)}
    for conv_no, conv in enumerate(convs):
        scope = scope_of[conv.id]
        if scopes and scope not in scopes:
            if conv.id not in seen_convs:
                res.skipped_scope += 1
            seen_convs.add(conv.id)
            continue
        title = _title_of(conv, names)
        kept = False
        for i, turn in enumerate(conv.turns):
            if turn.role != "human":
                continue
            if since_utc is not None:
                w = window_stamp(conv, i)
                if w is None:
                    res.skipped_undated += 1
                    continue
                if w < since_utc:
                    continue
            kept = True
            stamp, _ = message_stamp(conv, i)
            date = message_date(conv, i)
            own = turn.ts.isoformat() if turn.ts is not None else f"#{i}"
            # the whole message is redacted first and split into sentences afterwards, so a name or number that a full
            # stop or a line break runs through ("Wendeline J. Quabbenhurst") is found whole
            shown = _redact(turn.text, names)
            for pos, (a, b) in enumerate(sentence_spans(shown)):
                text = line_key(shown[a:b])
                if not text:
                    continue
                # the same message read twice (two export files, a resumed session) is one occurrence
                ident = (turn.uid, pos) if turn.uid else (conv.id, own, hash_text(turn.text), pos)
                when = _when(stamp, conv.id, conv_no, i, pos)
                slot = found.setdefault(scope, {}).setdefault(text, {})
                if ident not in slot or when < slot[ident][0]:
                    slot[ident] = (when, date, title)
        if conv.id not in counted and (kept or since_utc is None):
            counted.add(conv.id)
            res.conversations += 1
            res.by_source[conv.source] = res.by_source.get(conv.source, 0) + 1
        seen_convs.add(conv.id)
    for scope, by_key in found.items():
        taken: set[str] = set()
        for key in sorted(by_key):
            occ = sorted(by_key[key].values(), key=lambda o: o[0])
            res.sentences += len(occ)
            lid = line_id(scope, key, taken)
            taken.add(lid)
            guess = topic_guess(key)
            # a line that was written once with a time and once without is placed by the dated time: the undated
            # occurrence is listed (as "undated") but adds no date, so it cannot move the line after later lines
            dated = [o for o in occ if o[0][0] == 0]
            res.lines.append(
                Line(lid, scope, key, [o[1] for o in occ], [o[2] for o in occ], (dated or occ)[-1][0], guess)
            )
    order = cfg.scope_order()
    res.lines.sort(key=lambda ln: (order.index(ln.scope) if ln.scope in order else len(order), ln.scope, ln.when))
    return res


def hash_text(text: str) -> str:
    return hashlib.sha1(text.encode()).hexdigest()
