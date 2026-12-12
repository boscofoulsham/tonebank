"""Helpers for the history tests and the measurement script: load the round 18 sets, compare with the truth."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "fixtures"))

import review18_make as r18  # noqa: E402

from tonebank.parsers import load_source  # noqa: E402
from tonebank.topics import phrase_key  # noqa: E402


def norm_topic(label: str) -> str:
    """'phrase 'chef's kiss'' and 'phrase:chef's kiss' are one topic."""
    if label.startswith("phrase"):
        inner = label[len("phrase") :].strip(": ").strip("'")
        return "phrase:" + phrase_key(inner)
    return label


def r18_convs(name: str):
    with tempfile.TemporaryDirectory() as d:
        r18.write_export(r18.SETS[name], Path(d) / name, name * 4)
        convs, _ = load_source(Path(d) / name / "export.zip")
    return convs


def r18_ids(name: str) -> dict[str, str]:
    """chat code (B01) -> conversation id as the export writes it."""
    return {cid: f"7a2c8e10-{name * 4}-4d00-9000-{n:012d}" for n, (cid, *_rest) in enumerate(r18.SETS[name])}


def measure(statements, truth, ids):
    """Compare produced statements with the truth: (chat id, anchor words, topic).

    recall: share of true statements that appear with the right topic. precision: share of produced statements that
    are a true statement under the right topic (a produced statement that matches no true one counts against it)."""
    found, missing, misfiled = 0, [], []
    for cid, anchor, topic in truth:
        mine = [s for s in statements if s.conv_id == ids[cid] and _has(s, anchor)]
        if any(norm_topic(s.topic) == norm_topic(topic) for s in mine):
            found += 1
        elif mine:
            misfiled.append((cid, anchor, topic, sorted({s.topic for s in mine})))
        else:
            missing.append((cid, anchor, topic))
    good, spurious, wrong = 0, [], []
    by_id = {v: k for k, v in ids.items()}
    for s in statements:
        cid = by_id.get(s.conv_id)
        hits = [t for c, a, t in truth if c == cid and _has(s, a)]
        if not hits:
            spurious.append((cid, s.topic, s.rule, s.quote))
        elif any(norm_topic(t) == norm_topic(s.topic) for t in hits):
            good += 1
        else:
            wrong.append((cid, s.topic, hits, s.quote))
    return {
        "truth": len(truth),
        "found": found,
        "recall": found / len(truth),
        "produced": len(statements),
        "good": good,
        "precision": good / len(statements) if statements else 1.0,
        "missing": missing,
        "misfiled": misfiled,
        "spurious": spurious,
        "wrong_topic": wrong,
    }


def _has(s, anchor: str) -> bool:
    a = " ".join(anchor.lower().split())
    return a in " ".join(s.quote.lower().split())


def of_topic(statements, scope: str, topic: str):
    return [s for s in statements if s.scope == scope and norm_topic(s.topic) == norm_topic(topic)]


def case_section(statements, scope: str, topic: str) -> str:
    """The text of one topic in candidates.md, the way `tonebank harvest` writes it (what an agent reads)."""
    from tonebank import candidates as cand

    items = [cand.item_from_statement(s) for s in of_topic(statements, scope, topic)]
    text = cand.render(items, {}, [scope])
    return text[text.index("## Scope:") :]


def score_case(ticked_ids, statements, scope: str, topic: str, classes, code_of) -> tuple[bool, str]:
    """Exact when every class of current rules has a ticked statement and no ticked statement is outside them."""
    mine = of_topic(statements, scope, topic)
    allowed = {c for cls in classes for c in cls}
    ticked = [s for s in mine if s.id in ticked_ids]
    outside = [code_of(s) for s in ticked if code_of(s) not in allowed]
    missing = [cls for cls in classes if not any(code_of(s) in cls for s in ticked)]
    return not outside and not missing, f"outside={outside} missing={missing}"
