"""candidates.md: the human-reviewed file. Rendering, parsing and merging with an earlier copy."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .classify import TASKS
from .cluster import canon_tokens, distinguishers, jaccard
from .config import UNSCOPED
from .models import Candidate, Pair

MARKER = "<!-- tonebank:candidates v1 -->"
_ITEM = re.compile(r"^- \[([ xX])\]\s+(.*?)(?:\s*<!--\s*id:([0-9a-f]{8})\s*-->)?\s*$")
_SEEN = re.compile(r"^\s+- seen in (\d+) conversations?(?: \((\d+) corrections?\))?\s*$")
_DATES = re.compile(r"^\s+- dates:\s*(\d{4}-\d{2}-\d{2})(?: to (\d{4}-\d{2}-\d{2}))?\s*$")
_NEWER = re.compile(r"^\s+- replaces:\s*(.*)$")
_SUPER = re.compile(r"^\s+- superseded:\s*(.*)$")
_PROMOTED = re.compile(r"^\s+- promoted from:\s*(.*)$")
_STAND = re.compile(r"^\s+- standing:\s*yes\s*$")
_SCOPED = re.compile(r"^\s+- scoped:\s*yes\s*$")
_CONF = re.compile(r"^\s+- confidence:\s*(high|low)\s*$")
_SRC = re.compile(r"^\s+- sources:\s*(.*)$")
_INSTEAD = re.compile(r"^\s+- instead of:\s*(.*)$")
_WRITE = re.compile(r"^\s+- write:\s*(.*)$")
_SCOPE_H = re.compile(r"^##\s+Scope:\s*(.+?)\s*$")
_TASK_H = re.compile(r"^###\s+Task:\s*(.+?)\s*$")
_STATS = re.compile(r"^<!-- tonebank:harvest (.*?) -->$")


@dataclass
class Item:
    scope: str
    task: str
    text: str
    checked: bool = False
    id: str | None = None
    seen: int | None = None
    corrections: int | None = None
    sources: str = ""
    promoted: str = ""
    examples: list[Pair] = field(default_factory=list)
    extra: list[str] = field(default_factory=list)
    confidence: str = ""  # high, low or "" (hand-written or from an older file)
    held: bool = False  # would have been pre-ticked, but contradicts another rule of the same skill, order unclear
    first: str = ""  # dates of the oldest and newest chat that states it
    last: str = ""
    superseded: str = ""  # "on <date> by '<newer rule>'": a newer rule of the same skill replaced this one
    replaces: str = ""  # the older rule this one replaced, when it was ticked for that reason
    standing: bool = False  # a chat stated it as a standing rule or a change ("from now on", "going forward")
    scoped: bool = False  # the user named the kind of writing the rule is for, so it does not replace other sections


def _one_line(s: str) -> str:
    return " ".join(s.split())


def item_from_candidate(c: Candidate, checked: bool = False) -> Item:
    shown = c.sources[:5]
    src = "; ".join(f'"{t}" ({d})' if d else f'"{t}"' for t, d in shown)
    if len(c.sources) > 5:
        src += f"; +{len(c.sources) - 5} more"
    return Item(
        c.scope,
        c.task,
        c.text,
        checked,
        c.id,
        c.seen,
        c.occurrences,
        src,
        ", ".join(c.promoted),
        list(c.examples),
        confidence=c.confidence,
        first=c.first,
        last=c.last,
        standing=c.standing,
        scoped=c.scoped,
    )


def render(
    items: list[Item],
    stats: dict[str, int],
    scope_order: list[str],
    disputes: list[str] | None = None,
    superseded: list[str] | None = None,
) -> str:
    lines = [
        "# tonebank candidates",
        "",
        MARKER,
        "<!-- tonebank:harvest " + " ".join(f"{k}={v}" for k, v in stats.items()) + " -->",
        "",
        "Rules marked high confidence are ticked already: the same value in two or more chats, or from a rules list",
        'you wrote ("my rules:", "always ... from now on"). A rule said once is under "Review these", unticked: tick',
        "the ones you want. Edit the wording freely.",
        "Delete rules you do not want. Add your own as `- [x] Your rule.` under a `### Task:` heading, or directly",
        "under a `## Scope:` heading for a rule that covers every kind of writing in that scope.",
        "Then run `tonebank build`. Nothing is written into skills until you do.",
        "",
    ]
    if disputes:
        lines += [
            "## Conflicts to resolve",
            "",
            "Pairs of rules that contradict each other inside one skill are listed first: neither is ticked and",
            "`tonebank build` leaves out both while both are ticked. Tick the one you mean (or reword it) and leave the",
            "other unticked.",
            "",
        ]
        held = [d for d in disputes if "may have been taken back by" in d]
        pairs = [d for d in disputes if d not in held]
        lines += [f"- {_one_line(d)}" for d in pairs]
        if held:
            lines += [
                "",
                "### Held: a later sentence may have taken the rule back",
                "",
                "Each rule below is one rule, not a pair. A later instruction names it without repeating it, so it is not",
                "ticked and not built. Tick it only if it still stands.",
                "",
            ]
            lines += [f"- {_one_line(d)}" for d in held]
        lines.append("")
    if superseded:
        lines += [
            "## Superseded by newer rules",
            "",
            "Each of these was replaced by a rule from later chats (the newer one is ticked) and is not ticked. Tick it",
            "again only if you want the older value back, and untick the newer one.",
            "",
        ]
        lines += [f"- {_one_line(d)}" for d in superseded]
        lines.append("")
    scopes = sorted({i.scope for i in items}, key=lambda s: (scope_rank(s, scope_order), s))
    for scope in scopes:
        lines += [f"## Scope: {scope}", ""]
        if scope == UNSCOPED:
            lines += [
                "These chats matched none of your scopes, so nothing here is ticked and none of it goes into the",
                "everywhere skill. Tick a rule to build it into a separate `unscoped` skill, move it under the right",
                "business, or add that business's keyword to tonebank.toml and harvest again.",
                "",
            ]
        tasks = sorted({i.task for i in items if i.scope == scope}, key=task_rank)
        for task in tasks:
            lines += [f"### Task: {task}", ""]
            here = [i for i in items if i.scope == scope and i.task == task]
            ordered = [i for i in here if i.confidence != "low"] + [i for i in here if i.confidence == "low"]
            shown_head = False
            for it in ordered:
                if it.confidence == "low" and not shown_head and scope != UNSCOPED:
                    lines += ["#### Review these", ""]
                    shown_head = True
                tag = f" <!-- id:{it.id} -->" if it.id else ""
                lines.append(f"- [{'x' if it.checked else ' '}] {_one_line(it.text)}{tag}")
                if it.seen is not None:
                    n = it.corrections or it.seen
                    lines.append(
                        f"  - seen in {it.seen} conversation{'s' if it.seen != 1 else ''}"
                        f" ({n} correction{'s' if n != 1 else ''})"
                    )
                if it.last:
                    lines.append(f"  - dates: {it.first}" + (f" to {it.last}" if it.last != it.first else ""))
                if it.superseded:
                    lines.append(f"  - superseded: {it.superseded}")
                if it.replaces:
                    lines.append(f"  - replaces: {it.replaces}")
                if it.confidence:
                    lines.append(f"  - confidence: {it.confidence}")
                if it.standing:
                    lines.append("  - standing: yes")
                if it.scoped:
                    lines.append("  - scoped: yes")
                if it.promoted:
                    lines.append(f"  - promoted from: {it.promoted}")
                if it.sources:
                    lines.append(f"  - sources: {it.sources}")
                for ex in it.examples:
                    lines.append(f"  - instead of: {_one_line(ex.before)}")
                    lines.append(f"  - write: {_one_line(ex.after)}")
                lines += [ln for ln in it.extra]
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def scope_rank(scope: str, order: list[str]) -> int:
    return order.index(scope) if scope in order else len(order)


def task_rank(task: str) -> int:
    return TASKS.index(task) if task in TASKS else len(TASKS)


def parse(text: str) -> tuple[list[Item], dict[str, int]]:
    items, stats, _ = parse_all(text)
    return items, stats


def parse_all(text: str) -> tuple[list[Item], dict[str, int], list[str]]:
    """Items, harvest stats, and the ticked lines that sit before any `## Scope:` heading (no scope to put them in).

    A rule written under a `## Scope:` heading with no `### Task:` yet is that scope's `general` rule."""
    ignored: list[str] = []
    items: list[Item] = []
    stats: dict[str, int] = {}
    scope = task = ""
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
            scope, task, cur = m.group(1), "", None
            continue
        m = _TASK_H.match(raw)
        if m:
            task, cur = m.group(1), None
            continue
        m = _ITEM.match(raw)
        if m and not scope:
            if m.group(1) in "xX":
                ignored.append(re.sub(r"\s*<!--.*?-->", "", m.group(2)).strip())
            cur = None
            continue
        if m:
            text_only = re.sub(r"\s*<!--.*?-->", "", m.group(2)).strip()  # stray comments are not rule text
            cur = Item(scope, task or "general", text_only, m.group(1) in "xX", m.group(3))
            items.append(cur)
            pending_before = None
            continue
        if cur is None or not raw.startswith("  "):
            continue
        if (m := _SEEN.match(raw)) is not None:
            cur.seen = int(m.group(1))
            cur.corrections = int(m.group(2)) if m.group(2) else None
        elif (m := _DATES.match(raw)) is not None:
            cur.first, cur.last = m.group(1), m.group(2) or m.group(1)
        elif (m := _SUPER.match(raw)) is not None:
            cur.superseded = m.group(1)
        elif (m := _NEWER.match(raw)) is not None:
            cur.replaces = m.group(1)
        elif (m := _CONF.match(raw)) is not None:
            cur.confidence = m.group(1)
        elif _STAND.match(raw):
            cur.standing = True
        elif _SCOPED.match(raw):
            cur.scoped = True
        elif (m := _PROMOTED.match(raw)) is not None:
            cur.promoted = m.group(1)
        elif (m := _SRC.match(raw)) is not None:
            cur.sources = m.group(1)
        elif (m := _INSTEAD.match(raw)) is not None:
            pending_before = m.group(1)
        elif (m := _WRITE.match(raw)) is not None:
            if pending_before is not None:
                cur.examples.append(Pair(pending_before, m.group(1)))
            pending_before = None
        elif raw.strip():
            cur.extra.append(raw)
    return items, stats, ignored


def merge(old: list[Item], new: list[Item], similarity: float) -> tuple[list[Item], int, int]:
    """Carry ticks and edited wording from `old` into `new`.

    Returns (items, matched, kept_unmatched). Old items that no longer appear are kept only if
    ticked or hand-written (no id), so a re-harvest never silently drops a decision.
    """
    by_id = {o.id: o for o in old if o.id}
    used: set[int] = set()
    out: list[Item] = []
    matched = 0
    old_tokens = [canon_tokens(o.text) for o in old]
    for n in new:
        hit = by_id.get(n.id) if n.id else None
        if hit is None or id(hit) in used:
            n_tok = canon_tokens(n.text)
            n_sig = distinguishers(n.text)
            from_scopes = {x.strip() for x in n.promoted.split(",") if x.strip()}
            best, best_sim = None, 0.0
            for o, ot in zip(old, old_tokens, strict=False):
                if id(o) in used:
                    continue  # a rule's task can change between harvests (email -> general), so it is not matched on
                # a rule promoted since the last harvest may still sit under one of its old scopes
                if o.scope != n.scope and o.scope not in from_scopes:
                    continue
                if distinguishers(o.text) != n_sig:
                    continue
                sim = jaccard(n_tok, ot) + (0.001 if o.task == n.task else 0.0)  # same task wins a tie
                if sim >= similarity and sim > best_sim:
                    best, best_sim = o, sim
            hit = best
        if hit is None:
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
