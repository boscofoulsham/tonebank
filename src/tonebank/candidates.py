"""candidates.md: the file you (or the coding agent helping you) read.

Per scope it holds every sentence you wrote, oldest first, one checkbox line each: the sentence exactly as written,
then its date, the chat title and, when you wrote the same sentence more than once, every date. Nothing is judged.
You tick the lines that state a rule that holds now; `tonebank build` reads only the ticked lines.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from .config import UNSCOPED
from .models import Line

MARKER = "<!-- tonebank:candidates v3 -->"
_ITEM = re.compile(r"^- \[([ xX])\]\s+(.*?)(?:\s*<!--\s*id:([0-9a-f]{8})\s*-->)?\s*$")
_DATE = re.compile(r"^\s+- date:\s*(.*?)\s*$")
_DATES = re.compile(r"^\s+- said (\d+) times:\s*(.*?)\s*$")
_CHAT = re.compile(r"^\s+- chat:\s*(.*)$")
_CHATS = re.compile(r"^\s+- chats:\s*(.*)$")
_TOPIC = re.compile(r"^\s+- topic guess:\s*(.*?)\s*$")
_WRITING = re.compile(r"^\s+- writing:\s*(\S.*?)\s*$")
_SCOPE_H = re.compile(r"^##\s+Scope:\s*(.+?)\s*$")
_STATS = re.compile(r"^<!-- tonebank:harvest (.*?) -->$")
UNDATED = "undated"


@dataclass
class Item:
    scope: str
    text: str
    checked: bool = False
    id: str | None = None
    dates: list[str] = field(default_factory=list)  # one per time written; "" when unknown
    chats: list[str] = field(default_factory=list)
    topic: str = ""  # tonebank's guess, or ""
    writing: str = "general"  # the kind of writing the line applies to; set by the reader, never by tonebank
    extra: list[str] = field(default_factory=list)  # any other indented lines, kept as they are

    @property
    def date(self) -> str:
        dated = [d for d in self.dates if d]
        return dated[-1] if dated else ""

    @property
    def times(self) -> int:
        return max(len(self.dates), 1)


def _one_line(s: str) -> str:
    return " ".join(s.split())


def _j(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def item_from_line(ln: Line) -> Item:
    return Item(ln.scope, ln.text, False, ln.id, list(ln.dates), list(ln.chats), ln.topic)


def scope_rank(scope: str, order: list[str]) -> int:
    return order.index(scope) if scope in order else len(order)


def render(items: list[Item], stats: dict[str, int], scope_order: list[str]) -> str:
    lines = [
        "# tonebank candidates",
        "",
        MARKER,
        "<!-- tonebank:harvest " + " ".join(f"{k}={v}" for k, v in stats.items()) + " -->",
        "",
        "Every sentence you wrote, by scope, oldest first, exactly as you wrote it, except that some personal details are",
        "replaced by [placeholders]. The names you listed are always replaced. Emails, phone numbers, web addresses, UK",
        "postcodes in capitals, street lines (such as at 12 Mill Lane) and amounts with a currency sign or word are replaced",
        "on a best-effort basis: some forms get past, so read every line for personal details before you tick it, and",
        "read the built skill before you upload it. tonebank has not read the list for rules and has ticked nothing: you",
        "do (or the coding agent helping you: `tonebank guide`). Pick out the lines that state a rule that holds now and tick them `- [x]`.",
        "A later line can change, narrow or take back an earlier one, so read from top to bottom. You can reword a ticked",
        "line (the skill then says what you wrote), add `  - writing: email` (or social, code, docs, or a word or two",
        "of your own such as newsletter) under a line that applies to one kind of writing, or add your own `- [x] Your",
        "rule.` under a scope. A line said more than once appears once, at the place of its last dated time, with every",
        "date (`(estimated)` means the message had no time of its own; `undated` adds no date and does not move the line).",
        "`topic guess` is only a hint. Then run `tonebank build`.",
        "",
    ]
    scopes = sorted({i.scope for i in items}, key=lambda s: (scope_rank(s, scope_order), s))
    for scope in scopes:
        lines += [f"## Scope: {scope}", ""]
        if scope == UNSCOPED:
            lines += [
                "These chats matched none of your scopes. Tick a line to build it into a separate `unscoped` skill,",
                "move it under the right business, or add that business's keyword to tonebank.toml and harvest again.",
                "",
            ]
        for it in (i for i in items if i.scope == scope):
            tag = f" <!-- id:{it.id} -->" if it.id else ""
            lines.append(f"- [{'x' if it.checked else ' '}] {_one_line(it.text)}{tag}")
            if it.dates:
                shown = [d or UNDATED for d in it.dates]
                if len(shown) == 1:
                    if it.dates[0]:
                        lines.append(f"  - date: {shown[0]}")
                    lines.append(f"  - chat: {_j(it.chats[0])}")
                else:
                    lines.append(f"  - said {len(shown)} times: {', '.join(shown)}")
                    lines.append(f"  - chats: {_j(it.chats)}")
            if it.topic:
                lines.append(f"  - topic guess: {it.topic}")
            if it.writing != "general":
                lines.append(f"  - writing: {it.writing}")
            lines += list(it.extra)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def parse(text: str) -> tuple[list[Item], dict[str, int]]:
    items, stats, _ = parse_all(text)
    return items, stats


def _unj(raw: str):  # noqa: ANN202
    try:
        return json.loads(raw)
    except ValueError:
        return raw.strip().strip('"')


def parse_all(text: str) -> tuple[list[Item], dict[str, int], list[str]]:
    """Items, harvest stats, and the ticked lines that sit before any `## Scope:` heading (no scope to put them in)."""
    ignored: list[str] = []
    items: list[Item] = []
    stats: dict[str, int] = {}
    scope = ""
    cur: Item | None = None
    for raw in re.split(r"\r?\n", text):  # not splitlines(): U+2028 can stand inside a line
        m = _STATS.match(raw)
        if m:
            for kv in m.group(1).split():
                k, _, v = kv.partition("=")
                if v.isdigit():
                    stats[k] = int(v)
            continue
        m = _SCOPE_H.match(raw)
        if m:
            scope, cur = m.group(1), None
            continue
        if raw.startswith("#"):  # any other heading you add is only a heading
            cur = None
            continue
        m = _ITEM.match(raw)
        if m and not scope:
            if m.group(1) in "xX":
                ignored.append(m.group(2).strip())
            cur = None
            continue
        if m:
            cur = Item(scope, m.group(2).strip(), m.group(1) in "xX", m.group(3))
            items.append(cur)
            continue
        if cur is None or not raw.startswith("  "):
            continue
        if (m := _DATE.match(raw)) is not None:
            cur.dates = ["" if m.group(1) == UNDATED else m.group(1)]
        elif (m := _DATES.match(raw)) is not None:
            cur.dates = ["" if d.strip() == UNDATED else d.strip() for d in re.split(r",\s+", m.group(2))]
        elif (m := _CHAT.match(raw)) is not None:
            v = _unj(m.group(1))
            cur.chats = [v if isinstance(v, str) else m.group(1)]
        elif (m := _CHATS.match(raw)) is not None:
            v = _unj(m.group(1))
            cur.chats = [str(x) for x in v] if isinstance(v, list) else [m.group(1)]
        elif (m := _TOPIC.match(raw)) is not None:
            cur.topic = m.group(1)
        elif (m := _WRITING.match(raw)) is not None:
            cur.writing = " ".join(m.group(1).lower().split())  # any short name: email, newsletter, subject line
        elif raw.strip():
            cur.extra.append(raw)
    return items, stats, ignored


def merge(old: list[Item], new: list[Item]) -> tuple[list[Item], int, int]:
    """Carry ticks, reworded text and `writing` lines from `old` into `new`, matched by id.

    Returns (items, matched, kept_unmatched). Old items that no longer appear are kept only if ticked or
    hand-written (no id), so a re-harvest never silently drops a decision."""
    by_id = {o.id: o for o in old if o.id}
    used: set[int] = set()
    out: list[Item] = []
    matched = 0
    for n in new:
        hit = by_id.get(n.id) if n.id else None
        if hit is None or id(hit) in used:
            out.append(n)
            continue
        used.add(id(hit))
        matched += 1
        n.text = hit.text
        n.checked = hit.checked
        n.writing = hit.writing
        n.extra = hit.extra
        out.append(n)
    kept = 0
    for o in old:
        if id(o) not in used and (o.checked or not o.id):
            out.append(o)
            kept += 1
    return out, matched, kept
