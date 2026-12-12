"""Print recall and precision of topic assignment on the invented fixture sets: `python tests/measure_topics.py`.

recall = true statements filed under the right scope and topic / true statements.
precision = produced statements that match a true statement and its topic / produced statements."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "fixtures"))
sys.path.insert(0, str(Path(__file__).parent))

import evolving_make as evo  # noqa: E402
import histories_lib as L  # noqa: E402
import review18_truth as truth  # noqa: E402

from tonebank import parsers  # noqa: E402
from tonebank.config import Config, parse_config  # noqa: E402
from tonebank.harvest import harvest  # noqa: E402


def measure_all() -> dict[str, dict]:
    out = {}
    res = harvest(L.r18_convs("b"), Config())
    out["b"] = L.measure(res.statements, truth.parse(truth.STATEMENTS_B), L.r18_ids("b"))
    cfg = parse_config({"scopes": {k: {"keywords": v} for k, v in truth.SCOPES_A.items()}})
    res = harvest(L.r18_convs("a"), cfg)
    inv = {v: k for k, v in L.r18_ids("a").items()}
    mine = [s for s in res.statements if s.conv_id in inv]
    out["a"] = L.measure(mine, truth.parse(truth.STATEMENTS_A), L.r18_ids("a"))
    convs = parsers.parse_claude_ai_data(evo.conversations())[0]
    res = harvest(convs, parse_config({"scopes": {k: {"keywords": v} for k, v in evo.SCOPES.items()}}))
    rows = [r for c in evo.CASES.values() for r in c["statements"]]
    out["e"] = L.measure(res.statements, rows, {code: f"evo-{code}" for code, *_ in rows})
    return out


if __name__ == "__main__":
    names = {"a": "scoped businesses", "b": "evolving user", "e": "18 invented evolving cases"}
    for k, m in measure_all().items():
        print(
            f"set {k} ({names[k]}): recall {m['recall']:.4f} precision {m['precision']:.4f}  {m}"
            if False
            else f"set {k} ({names[k]}): recall {m['recall']:.4f}, precision {m['precision']:.4f}, "
            f"spurious {len(m['spurious'])}, wrong topic {len(m['wrong_topic'])}, missing {len(m['missing'])}"
        )
