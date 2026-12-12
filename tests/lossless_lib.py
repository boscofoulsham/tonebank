"""An independent check of candidates.md against a reviewer's truth file.

It reads the chats itself (not with tonebank's parsers), and counts, for every statement the truth file lists:
lost (no line of the right scope holds it), scope leaks, dates that do not include the message's day, and lines out
of time order. Used by test_lossless.py on the review 19 and review 20 data.
"""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

TOKEN = re.compile(r"\[(?:name|email|phone|url|amount|postcode|address)\]")
PUNCT = re.compile(r"[\W_]+")


def norm(s: str) -> str:
    return " ".join(s.casefold().split())


SENSITIVE = re.compile(
    r"\b\d{1,4}\s+(?:\w+\s+){1,3}(?:street|road|lane|avenue)\b|\b[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}\b|[\w.+-]+@[\w.-]+\.\w+|[\u00a3$\u20ac]\s?[\d,.]+\d|\b0(?:7700 900|1632 960)[ \d]*\d\b|\b0(?:7700|1632) ?9\d\d ?\d{3}\b",
    re.I,
)
NAMES: list[str] = []


def bare(s: str) -> str:
    """Letters and digits only, redaction tokens, listed names, emails and phone numbers removed: what has to survive
    for a statement to count as kept."""
    s = SENSITIVE.sub("", TOKEN.sub("", s))
    for n in NAMES:
        s = re.sub(re.escape(n), "", s, flags=re.I)
    return PUNCT.sub("", s.casefold())


def read_chats(data: Path, sets: list[str]) -> dict[str, tuple[str | None, list[str]]]:
    chats: dict[str, tuple[str | None, list[str]]] = {}
    for st in sets:
        if st in ("a", "b"):
            for c in json.loads(zipfile.ZipFile(data / st / "export.zip").read("conversations.json")):
                hum = [(m["text"] or m["content"][0]["text"]) for m in c["chat_messages"] if m["sender"] == "human"]
                chats[c["uuid"][4:]] = (c["name"], hum)
            for f in sorted((data / st).glob("claude/projects/*/*.jsonl")):
                hum = []
                for line in f.read_text().splitlines():
                    if not line.startswith('{"'):
                        continue
                    r = json.loads(line)
                    if r.get("type") == "user" and not r.get("isMeta") and isinstance(r["message"]["content"], str):
                        hum.append(r["message"]["content"])
                chats[f.stem] = (None, hum)
        if st == "c":
            for f in sorted((data / "c" / "transcripts").glob("*.md")):
                parts = re.split(r"^(User|Assistant): ", f.read_text(), flags=re.M)[1:]
                hum = [parts[2 * i + 1].strip() for i in range(len(parts) // 2) if parts[2 * i] == "User"]
                chats[f.stem] = (None, hum)
    return chats


def parse_lines(text: str) -> list[dict]:
    """The checkbox lines of candidates.md with their scope, in file order (my own parser)."""
    out: list[dict] = []
    scope = ""
    for raw in text.splitlines():
        if raw.startswith("## Scope: "):
            scope = raw[10:].strip()
            continue
        m = re.match(r"^- \[([ xX])\] (.*?)(?: <!-- id:([0-9a-f]{8}) -->)?$", raw)
        if m and scope:
            out.append({"scope": scope, "text": m.group(2), "id": m.group(3), "ticked": m.group(1) != " "})
            continue
        m = re.match(r"^  - (date|said \d+ times|chat|chats): (.*)$", raw)
        if m and out:
            k = m.group(1)
            if k == "date":
                out[-1]["dates"] = [m.group(2)]
            elif k.startswith("said"):
                out[-1]["dates"] = m.group(2).split(", ")
            elif k == "chat":
                out[-1]["chats"] = [json.loads(m.group(2))]
            else:
                out[-1]["chats"] = json.loads(m.group(2))
    return out


def covers(line_text: str, anchor: str) -> bool:
    return bare(anchor) in bare(line_text) and bool(bare(anchor))


def anchor_kept(anchor: str, lines: list[dict]) -> list[dict]:
    """The lines that together hold the anchor: one line that contains it, or the lines that each hold a part of it
    and leave nothing of it over."""
    one = [ln for ln in lines if covers(ln["text"], anchor)]
    if one:
        return one
    rest = bare(anchor)
    used: list[dict] = []
    for ln in lines:
        b = bare(ln["text"])
        if b and b in rest:
            rest = rest.replace(b, "", 1)
            used.append(ln)
    return used if not rest and used else []


def score(data: Path, sets: list[str], candidates: str, names: list[str] = ()) -> dict:  # noqa: B006
    truth = [t for t in json.loads((data / "truth.json").read_text()) if t["set"] in sets]
    NAMES[:] = names
    chats = read_chats(data, sets)
    lines = parse_lines(candidates)
    res = {"truth": 0, "lost": [], "leaks": [], "date_bad": [], "order_bad": [], "nonexact": []}
    # every line is an exact piece of some message the user wrote
    flat = [bare(m) for _, hum in chats.values() for m in hum]
    for ln in lines:
        if ln["ticked"] and ln["id"] is None:
            continue
        b = bare(ln["text"])
        if b and not any(b in f for f in flat):
            res["nonexact"].append(ln["text"])
    by_line: dict[int, list[dict]] = {}
    for t in truth:
        if t.get("kind", "R") != "R":
            continue
        res["truth"] += 1
        scope_lines = [ln for ln in lines if ln["scope"] == t["scope"]]
        hits = anchor_kept(t["anchor"], scope_lines)
        if not hits:
            res["lost"].append((t["code"], t["anchor"]))
            if any(anchor_kept(t["anchor"], [ln]) for ln in lines if ln["scope"] != t["scope"]):
                res["leaks"].append((t["code"], t["anchor"]))
            continue
        right = [h for h in hits if any((d or "").startswith((t.get("date") or "?")[:10]) for d in h.get("dates", []))]
        if t.get("date") and not right:
            res["date_bad"].append((t["code"], t["anchor"], t["date"], [h.get("dates") for h in hits]))
        by_line.setdefault(id((right or hits)[0]), []).append(t)
    # file order inside a scope follows the time of the last time each line was written
    for scope in {ln["scope"] for ln in lines}:
        seq = []
        for ln in (x for x in lines if x["scope"] == scope):
            rows = by_line.get(id(ln), [])
            stamps = [r["sort"] for r in rows if r.get("date")]
            if stamps:
                seq.append((max(stamps), ln["text"]))
        if [s for s, _ in seq] != sorted(s for s, _ in seq):
            res["order_bad"].append(scope)
    return res
