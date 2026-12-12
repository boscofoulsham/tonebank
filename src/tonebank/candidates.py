"""candidates.md: the file you review. It holds, per scope and topic, every statement in time order.

Each statement is one checkbox line (the rule as a sentence) with the date, the chat title, your own words
(`quote`, a JSON string so that it is exact) and how many chats state the same rule (`seen`). `tonebank build`
reads only the ticked lines.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from .classify import TASKS
from .config import UNSCOPED
from .models import Pair, Statement
from .rulekinds import is_lift
from .topics import order_of

MARKER = "<!-- tonebank:candidates v2 -->"
_ITEM = re.compile(r"^- \[([ xX])\]\s+(.*?)(?:\s*<!--\s*id:([0-9a-f]{8})\s*-->)?\s*$")
_DATE = re.compile(r"^\s+- date:\s*(.*?)\s*$")
_CHAT = re.compile(r"^\s+- chat:\s*(.*)$")
_QUOTE = re.compile(r"^\s+- quote:\s*(.*)$")
_SEEN = re.compile(r"^\s+- seen:\s*(\d+)\b.*$")
_WRITING = re.compile(r"^\s+- writing:\s*(\S+)\s*$")
_KIND = re.compile(r"^\s+- kind:\s*(\S+)\s*$")
_INSTEAD = re.compile(r"^\s+- instead of:\s*(.*)$")
_WRITE = re.compile(r"^\s+- write:\s*(.*)$")
_SCOPE_H = re.compile(r"^##\s+Scope:\s*(.+?)\s*$")
_TOPIC_H = re.compile(r"^###\s+Topic:\s*(.+?)\s*$")
_STATS = re.compile(r"^<!-- tonebank:harvest (.*?) -->$")


@dataclass
class Item:
    scope: str
    topic: str
    text: str
    checked: bool = False
    id: str | None = None
    date: str = ""
    chat: str = ""
    quote: str = ""
    seen: int | None = None  # None: written by hand
    writing: str = "general"
    kind: str = "rule"
    examples: list[Pair] = field(default_factory=list)
    extra: list[str] = field(default_factory=list)

    @property
    def task(self) -> str:
        return self.writing


def _one_line(s: str) -> str:
    return " ".join(s.split())


def _j(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def item_from_statement(s: Statement) -> Item:
    ex = [s.pair] if s.pair else []
    kind = "release" if s.kind == "rule" and is_lift(s.rule) else s.kind
    return Item(s.scope, s.topic, s.rule, s.checked, s.id, s.date, s.title, s.quote, s.recurrence, s.task, kind, ex)


def scope_rank(scope: str, order: list[str]) -> int:
    return order.index(scope) if scope in order else len(order)


def topic_rank(topic: str) -> tuple[int, str]:
    return order_of(topic)


def task_rank(task: str) -> int:
    return TASKS.index(task) if task in TASKS else len(TASKS)


def render(items: list[Item], stats: dict[str, int], scope_order: list[str]) -> str:
    lines = [
        "# tonebank candidates",
        "",
        MARKER,
        "<!-- tonebank:harvest " + " ".join(f"{k}={v}" for k, v in stats.items()) + " -->",
        "",
        "Every rule-like statement you made, by scope and topic, oldest first. tonebank does not decide which one is",
        "current: you do (or the coding agent helping you: `tonebank guide`). Tick `- [x]` the statements that should be",
        "in your skill now. A later statement can change, narrow or take back an earlier one, so read each topic from",
        "top to bottom. Ticked already: a topic whose whole history is one rule said in two or more chats.",
        "`quote` is your own wording; `seen` is how many chats state the same rule. You can edit the rule text, delete",
        "lines, or add your own as `- [x] Your rule.` under a `### Topic:` heading. Then run `tonebank build`.",
        "",
    ]
    scopes = sorted({i.scope for i in items}, key=lambda s: (scope_rank(s, scope_order), s))
    for scope in scopes:
        lines += [f"## Scope: {scope}", ""]
        if scope == UNSCOPED:
            lines += [
                "These chats matched none of your scopes, so nothing here is ticked. Tick a rule to build it into a",
                "separate `unscoped` skill, move it under the right business, or add that business's keyword to",
                "tonebank.toml and harvest again.",
                "",
            ]
        topics = sorted({i.topic for i in items if i.scope == scope}, key=topic_rank)
        for topic in topics:
            lines += [f"### Topic: {topic}", ""]
            for it in (i for i in items if i.scope == scope and i.topic == topic):
                tag = f" <!-- id:{it.id} -->" if it.id else ""
                lines.append(f"- [{'x' if it.checked else ' '}] {_one_line(it.text)}{tag}")
                if it.seen is not None:
                    if it.date:
                        lines.append(f"  - date: {it.date}")
                    lines.append(f"  - chat: {_j(it.chat)}")
                    lines.append(f"  - quote: {_j(it.quote)}")
                    lines.append(f"  - seen: {it.seen} chat{'s state' if it.seen != 1 else ' states'} this rule")
                    lines.append(f"  - writing: {it.writing}")
                    if it.kind != "rule":
                        lines.append(f"  - kind: {it.kind}")
                for ex in it.examples:
                    lines.append(f"  - instead of: {_one_line(ex.before)}")
                    lines.append(f"  - write: {_one_line(ex.after)}")
                lines += list(it.extra)
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def parse(text: str) -> tuple[list[Item], dict[str, int]]:
    items, stats, _ = parse_all(text)
    return items, stats


def _unj(raw: str) -> str:
    try:
        v = json.loads(raw)
    except ValueError:
        return raw.strip().strip('"')
    return v if isinstance(v, str) else raw


def parse_all(text: str) -> tuple[list[Item], dict[str, int], list[str]]:
    """Items, harvest stats, and the ticked lines that sit before any `## Scope:` heading (no scope to put them in).

    A rule written under a `## Scope:` heading with no `### Topic:` yet is filed under `unsorted`."""
    ignored: list[str] = []
    items: list[Item] = []
    stats: dict[str, int] = {}
    scope = topic = ""
    cur: Item | None = None
    pending_before: str | None = None
    for raw in text.splitlines():
        m = _STATS.match(raw)
        if m:
            for kv in m.group(1).split():
                k, _, v = kv.partition("=")
                if v.isdigit():
                    stats[k] = int(v)
            continue
        m = _SCOPE_H.match(raw)
        if m:
            scope, topic, cur = m.group(1), "", None
            continue
        m = _TOPIC_H.match(raw)
        if m:
            topic, cur = m.group(1), None
            continue
        m = _ITEM.match(raw)
        if m and not scope:
            if m.group(1) in "xX":
                ignored.append(re.sub(r"\s*<!--.*?-->", "", m.group(2)).strip())
            cur = None
            continue
        if m:
            text_only = re.sub(r"\s*<!--.*?-->", "", m.group(2)).strip()
            cur = Item(scope, topic or "unsorted", text_only, m.group(1) in "xX", m.group(3))
            items.append(cur)
            pending_before = None
            continue
        if cur is None or not raw.startswith("  "):
            continue
        if (m := _DATE.match(raw)) is not None:
            cur.date = "" if m.group(1) == "undated" else m.group(1)
        elif (m := _CHAT.match(raw)) is not None:
            cur.chat = _unj(m.group(1))
        elif (m := _QUOTE.match(raw)) is not None:
            cur.quote = _unj(m.group(1))
        elif (m := _SEEN.match(raw)) is not None:
            cur.seen = int(m.group(1))
        elif (m := _WRITING.match(raw)) is not None:
            cur.writing = m.group(1)
        elif (m := _KIND.match(raw)) is not None:
            cur.kind = m.group(1)
        elif (m := _INSTEAD.match(raw)) is not None:
            pending_before = m.group(1)
        elif (m := _WRITE.match(raw)) is not None:
            if pending_before is not None:
                cur.examples.append(Pair(pending_before, m.group(1)))
            pending_before = None
        elif raw.strip():
            cur.extra.append(raw)
    return items, stats, ignored


def merge(old: list[Item], new: list[Item]) -> tuple[list[Item], int, int]:
    """Carry ticks and edited wording from `old` into `new`, matched by id.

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
        if hit.examples:
            n.examples = hit.examples
        n.extra = hit.extra
        out.append(n)
    kept = 0
    for o in old:
        if id(o) not in used and (o.checked or not o.id):
            out.append(o)
            kept += 1
    return out, matched, kept
