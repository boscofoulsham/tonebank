# ruff: noqa
"""Score candidates.md against truth.json (independent parser). usage: score_sets.py DATA SET CANDIDATES.md [SET2 ...]
Prints lost, topic recall/precision, scope leaks, order, date monotonicity, quote exactness, labels."""

import json
import re
import sys
import zipfile
from pathlib import Path

DATA = Path(sys.argv[1])
SETS = sys.argv[2].split(",")
CAND = Path(sys.argv[3])
truth = [t for t in json.loads((DATA / "truth.json").read_text()) if t["set"] in SETS]
norm = lambda s: " ".join(s.lower().split())
RED = re.compile(r"\[[a-z ]+\]")

# ---- my own view of the chats: code -> (title, [(turn, role, text, ts)])
chats = {}
for st in SETS:
    if st in ("a", "b"):
        conv = json.loads(zipfile.ZipFile(DATA / st / "export.zip").read("conversations.json"))
        for c in conv:
            code = c["uuid"][4:]
            msgs = [
                (i, m["sender"], m["text"] or m["content"][0]["text"], m["created_at"])
                for i, m in enumerate(c["chat_messages"])
            ]
            chats[code] = (c["name"], msgs, c["created_at"][:10])
        for f in sorted((DATA / st).glob("claude/projects/*/*.jsonl")):
            rows = [json.loads(l) for l in f.read_text().splitlines() if l.startswith('{"')]
            msgs = []
            for r in rows:
                if r.get("type") in ("user", "assistant") and not r.get("isMeta"):
                    c = r["message"]["content"]
                    if isinstance(c, list):
                        c = " ".join(b.get("text", "") for b in c if b.get("type") == "text")
                    if c:
                        msgs.append((len(msgs), "human" if r["type"] == "user" else "assistant", c, r["timestamp"]))
            chats[f.stem] = (None, msgs, msgs[0][3][:10])
    if st == "c":
        for n, f in enumerate(sorted((DATA / "c/transcripts").glob("*.md"))):
            parts = re.split(r"^(User|Assistant): ", f.read_text(), flags=re.M)[1:]
            msgs = [
                (i, "human" if parts[2 * i] == "User" else "assistant", parts[2 * i + 1].strip(), f"9999-{n:02d}")
                for i in range(len(parts) // 2)
            ]
            chats[f.stem] = (None, msgs, "")

# ---- parse candidates.md
items = []
scope = topic = None
cur = None
for line in CAND.read_text().splitlines():
    if line.startswith("## Scope: "):
        scope = line[10:].strip()
        continue
    if line.startswith("### Topic: "):
        topic = line[11:].strip()
        continue
    m = re.match(r"^- \[([ xX])\] (.*?)(?: <!-- id:(\w+) -->)?$", line)
    if m and scope:
        cur = dict(scope=scope, topic=topic, rule=m.group(2), id=m.group(3), ticked=m.group(1) != " ", kind="rule")
        items.append(cur)
        continue
    m = re.match(r"^  - (date|chat|quote|seen|writing|kind): (.*)$", line)
    if m and cur is not None:
        v = m.group(2)
        cur[m.group(1)] = json.loads(v) if m.group(1) in ("chat", "quote") else v


def human_texts(code):
    return [t for i, r, t, ts in chats[code][1] if r == "human"]


def quote_exact(q, code):
    pieces = [p for p in RED.split(q) if p]
    for t in human_texts(code):
        pos = 0
        ok = True
        for p in pieces:
            k = t.find(p, pos)
            if k < 0:
                ok = False
                break
            pos = k + len(p)
        if ok:
            return True
    return False


def anchor_in(q, anchor):
    a = norm(RED.sub("", anchor))
    qq = norm(q)
    # anchors with redacted names: compare with names removed on both sides
    for nm in ("jory", "petroc", "kensa"):
        a = a.replace(nm, "")
        qq = qq.replace(nm, "")
    qq = RED.sub("", qq)
    a = re.sub(r"07700 900461|01632 960 418|\S+@\S+example\.com|£4\.50", "", a)
    qq = re.sub(r"\s+", " ", qq)
    a = re.sub(r"\s+", " ", a)
    return a.strip() in qq


# attribute each item to a chat: the chat whose human text contains the quote
def item_code(it):
    hits = [c for c in chats if quote_exact(it.get("quote", ""), c)]
    if len(hits) > 1:
        t = [c for c in hits if chats[c][0] == it.get("chat")]
        hits = t or hits
    return hits


expected_scope = {}
for t in truth:
    expected_scope[t["code"]] = t["scope"]
res = dict(
    truth=len(truth),
    produced=len(items),
    lost=[],
    misfiled=[],
    wrongscope=[],
    spurious=[],
    leaks=[],
    nonexact=[],
    label_bad=[],
    order_bad=[],
    date_bad=[],
)
matched = {}
for k, t in enumerate(truth):
    cands = [it for it in items if t["code"] in item_code(it) and anchor_in(it.get("quote", ""), t["anchor"])]
    if not cands:
        res["lost"].append((t["code"], t["anchor"]))
        continue
    good = [it for it in cands if it["topic"] in t["topics"] and it["scope"] == t["scope"]]
    if not good:
        res["misfiled"].append((t["code"], t["anchor"], [(i["scope"], i["topic"]) for i in cands], t["topics"]))
        continue
    matched[k] = good
    for it in good:
        if it.get("kind", "rule") not in t["labels"]:
            res["label_bad"].append((t["code"], t["anchor"], it.get("kind", "rule"), t["labels"]))
good_items = {id(it) for g in matched.values() for it in g}
for it in items:
    codes = item_code(it)
    if not codes:
        res["nonexact"].append((it["scope"], it["topic"], it.get("quote")))
        continue
    if any(c in expected_scope and expected_scope[c] != it["scope"] for c in codes) and not any(
        expected_scope.get(c) == it["scope"] for c in codes
    ):
        res["leaks"].append((codes, it["scope"], it["topic"], it["rule"]))
    if id(it) not in good_items:
        res["spurious"].append((codes, it["scope"], it["topic"], it["rule"], it.get("quote"), it.get("kind", "rule")))
# order: within each (scope, topic), true statements in turn-timestamp order
ts_of = {}
for k, g in matched.items():
    t = truth[k]
    code = t["code"]
    msgs = chats[code][1]
    ts = [m[3] for m in msgs if m[0] == t["turn"]] if t["set"] != "a" or not code.startswith("cc-") else None
    if code.startswith("cc-"):
        hum = [m for m in msgs if m[1] == "human"]
        ts = [hum[1][3]]
    for it in g:
        ts_of[id(it)] = (ts[0] if ts else "", t["anchor"])
groups = {}
for n, it in enumerate(items):
    groups.setdefault((it["scope"], it["topic"]), []).append(it)
for key, lst in groups.items():
    seq = [ts_of[id(i)] for i in lst if id(i) in ts_of]
    if [s[0] for s in seq] != sorted(s[0] for s in seq):
        res["order_bad"].append((key, seq))
    dates = [i.get("date", "") for i in lst]
    dd = [d for d in dates if d != "undated"]
    if dd != sorted(dd) or (
        "undated" in dates and dates[dates.index("undated") :].count("undated") != len(dates) - dates.index("undated")
    ):
        res["date_bad"].append((key, dates))
found = len(matched)
lost = len(res["lost"])
print(
    f"sets={SETS} truth={len(truth)} produced={len(items)} topic-recall={found}/{len(truth)} lost={lost} misfiled={len(res['misfiled'])}"
)
prec_good = len(good_items)
print(
    f"topic-precision={prec_good}/{len(items)} spurious/wrong={len(res['spurious'])} scope-leaks={len(res['leaks'])} nonexact-quotes={len(res['nonexact'])} order-violations={len(res['order_bad'])} date-line-nonmonotone={len(res['date_bad'])} label-mismatches={len(res['label_bad'])}"
)
for k in ("lost", "misfiled", "spurious", "leaks", "nonexact", "order_bad", "date_bad", "label_bad"):
    for x in res[k]:
        print(f"  {k}: {x}")
