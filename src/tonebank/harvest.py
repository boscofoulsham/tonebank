"""Harvest: conversations in, every sentence you wrote out, filed by scope and in time order.

harvest does not read for rules. It lists. For each scope it writes every sentence the user wrote (every message
that follows an assistant message, and the first message of each chat; in practice every message you wrote), so that
nothing depends on a guess about what looks like a rule. A coding agent, or you, reads the list and picks out the
rules (see AGENTS.md or `tonebank guide`).

The only things left out are listed in NOISE below, and the list fails open: a sentence is dropped only when every
word of it is a greeting, thanks or praise, or when it holds no letter or digit at all. `--keep-all` turns that off.
Exact duplicates are collapsed into one line that carries a count and every date.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .classify import assign_scope
from .config import Config
from .errors import UserError
from .models import Conversation, Line
from .parsers import parse_ts
from .redact import compile_names, redact
from .topics import topic_of_sentence

# Sentences made only of these words are dropped (greetings, thanks, praise). Words that can answer a question the
# assistant asked ("yes", "no", "sure", "ok", "fine", "good") are never in this list.
_NOISE = (
    "hi hello hey hiya thanks thank thx cheers ta you so very much many a lot again all appreciated "
    "great perfect lovely brilliant cool awesome nice wonderful fantastic amazing excellent fab "
    "morning afternoon evening there claude"
)
NOISE_WORDS = frozenset(_NOISE.split())

_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
_LIST_MARK = re.compile(r"^(?:\d{1,3}[.)]|[a-z][.)]|[-*•])$")
_ABBREV = re.compile(r"(?:\b(?:e\.g|i\.e|mr|mrs|ms|dr|vs|approx|st)\.)$", re.I)
_WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)?", re.U)
_ALNUM = re.compile(r"[^\W_]", re.U)
CHUNK = 8000


@dataclass
class HarvestResult:
    conversations: int = 0
    by_source: dict[str, int] = field(default_factory=dict)
    sentences: int = 0  # every sentence found, before duplicates are collapsed and noise is dropped
    noise: int = 0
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
            "noise": self.noise,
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


def is_noise(sentence: str) -> bool:
    """True for a sentence that holds no letter or digit, or only greeting, thanks and praise words (NOISE_WORDS)."""
    if not _ALNUM.search(sentence):
        return True
    words = [w.casefold() for w in _WORD.findall(sentence)]
    return bool(words) and all(w in NOISE_WORDS for w in words)


def _redact(text: str, names) -> str:  # noqa: ANN001
    """Redact a sentence of any length: long ones in chunks, re-checking the joins."""
    if len(text) <= CHUNK:
        return redact(text, names)
    parts: list[str] = []
    pos = 0
    while pos < len(text):
        end = min(len(text), pos + CHUNK)
        if end < len(text):
            cut = text.rfind(" ", pos, end)
            end = cut + 1 if cut > pos else end
        parts.append(redact(text[pos:end], names))
        pos = end
    out = parts[0]
    for p in parts[1:]:
        window = out[-200:] + p[:200]
        fixed = redact(window, names)
        out = out[:-200] + fixed + p[200:] if len(out) > 200 else fixed + p[200:]
    return out


def _utc(t: datetime) -> datetime:
    return t.astimezone(timezone.utc).replace(tzinfo=None) if t.tzinfo else t


def message_stamp(conv: Conversation, turn_index: int) -> datetime | None:
    """When the message was written (UTC): its own time stamp, else the chat's creation time, else None."""
    t = conv.turns[turn_index].ts or conv.created
    return _utc(t) if t is not None else None


def message_date(conv: Conversation, turn_index: int) -> str:
    """The day (UTC) the user wrote the message; the chat's creation day marked "(chat date)" when the message has no
    time stamp of its own; "" when neither is known."""
    t = conv.turns[turn_index].ts
    if t is not None:
        return _utc(t).strftime("%Y-%m-%d")
    if conv.created is not None:
        return _utc(conv.created).strftime("%Y-%m-%d") + " (chat date)"
    return ""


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
        return (1, "", "", conv_no, turn, pos)
    return (0, stamp.isoformat(), conv_id, conv_no, turn, pos)


def harvest(
    convs: list[Conversation],
    cfg: Config,
    since: datetime | None = None,
    scopes: list[str] | None = None,
    keep_all: bool = False,
) -> HarvestResult:
    res = HarvestResult()
    names = compile_names(cfg.redact_names)
    if scopes:
        unknown = [s for s in scopes if s not in cfg.scope_order()]
        if unknown:
            raise UserError(f"--scope: unknown scope {', '.join(unknown)} (available: {', '.join(cfg.scope_order())})")
    since_utc = _utc(since) if since is not None else None
    seen_ids: set[str] = set()
    # scope -> key -> [(when, date, title, text)]
    found: dict[str, dict[str, list[tuple[tuple, str, str, str]]]] = {}
    conv_no = 0
    for conv in convs:
        if conv.id in seen_ids:
            continue
        seen_ids.add(conv.id)
        scope = assign_scope(conv, cfg)
        if scopes and scope not in scopes:
            res.skipped_scope += 1
            continue
        conv_no += 1
        res.conversations += 1
        res.by_source[conv.source] = res.by_source.get(conv.source, 0) + 1
        title = _redact(conv.title, names)
        kept = False
        for i, turn in enumerate(conv.turns):
            if turn.role != "human":
                continue
            stamp = message_stamp(conv, i)
            if since_utc is not None:
                if stamp is None:
                    res.skipped_undated += 1
                    continue
                if stamp < since_utc:
                    continue
            kept = True
            date = message_date(conv, i)
            for pos, (a, b) in enumerate(sentence_spans(turn.text)):
                raw = turn.text[a:b]
                text = line_key(_redact(raw.strip(), names))
                if not text:
                    continue
                res.sentences += 1
                if not keep_all and is_noise(text):
                    res.noise += 1
                    continue
                found.setdefault(scope, {}).setdefault(text, []).append(
                    (_when(stamp, conv.id, conv_no, i, pos), date, title, text)
                )
        if since_utc is not None and not kept:  # nothing of this chat is new enough
            conv_no -= 1
            res.conversations -= 1
            res.by_source[conv.source] -= 1
    for scope, by_key in found.items():
        taken: set[str] = set()
        for key in sorted(by_key):
            occ = sorted(by_key[key], key=lambda o: o[0])
            lid = line_id(scope, key, taken)
            taken.add(lid)
            guess = topic_of_sentence(key, {}) or ""
            if guess.startswith("phrase "):
                guess = ""
            res.lines.append(Line(lid, scope, key, [o[1] for o in occ], [o[2] for o in occ], occ[-1][0], guess))
    order = cfg.scope_order()
    res.lines.sort(key=lambda ln: (order.index(ln.scope) if ln.scope in order else len(order), ln.scope, ln.when))
    return res
