"""Run the pipeline on a generated export and score it: `python tests/realistic/evalset.py [set ...]`.

Three numbers per set, as in the README: pre-ticked precision (what `build` writes with no edits), pre-ticked
recall and all-candidates recall (what ticking every box would reach). The sets, their generators and their
scorers are the `SETS` below. "Corrected scopes" means the scopes in the truth file's config; "literal" means the
`tonebank scopes --write` output, unedited (only for sets that have chats naming businesses).
"""

from __future__ import annotations

import importlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

from tonebank import candidates as cand  # noqa: E402
from tonebank.build import build  # noqa: E402
from tonebank.cli import _items_from  # noqa: E402
from tonebank.config import parse_config  # noqa: E402
from tonebank.harvest import harvest  # noqa: E402
from tonebank.parsers import load_claude_ai, load_claude_code  # noqa: E402

SETS = {
    "tenth": ("tenth_make.py", "tenth_score", "cc"),
    "twelfth": ("twelfth_make.py", "twelfth_score", "cc"),
    "thirteenth": ("thirteenth_make.py", "thirteenth_score", "cc"),
    "fourteenth": ("fourteenth_make.py", "fourteenth_score", "cc"),
    "fourteenths": ("fourteenths_make.py", "fourteenths_score", None),
    "fifteenth": ("fifteenth_make.py", "fifteenth_score", None),
    "fifteenths": ("fifteenths_make.py", "fifteenths_score", None),
    "sixteenth": ("sixteenth_make.py", "sixteenth_score", None),
    "sixteenths": ("sixteenths_make.py", "sixteenths_score", None),
    "sixteenthc": ("sixteenthc_make.py", "sixteenthc_score", None),
    "seventeenth": ("seventeenth_make.py", "seventeenth_score", None),
    "seventeenths": ("seventeenths_make.py", "seventeenths_score", None),
    "seventeenthc": ("seventeenthc_make.py", "seventeenthc_score", None),
    "seventeenthd": ("seventeenthd_make.py", "seventeenthd_score", None),
    "eighteen": ("eighteen_make.py", "eighteen_score", None),
    "eighteens": ("eighteens_make.py", "eighteens_score", None),
    "eighteenc": ("eighteenc_make.py", "eighteenc_score", None),
    "nineteen": ("nineteen_make.py", "nineteen_score", None),
    "nineteens": ("nineteens_make.py", "nineteens_score", None),
    "eleventh": ("eleventh_make.py", "eleventh_score", "cc"),
    "ninth": ("ninth_make.py", "ninth_score", "cc"),
    "rev5": ("rev5_make.py", "rev5_score", "claude-projects"),
    "rev8": ("rev8_make.py", "rev8_score", "home/.claude/projects"),
    "rev10": ("rev10_make.py", "rev10_score", "home/.claude/projects"),
    "rev11": ("rev11_make.py", "rev11_score", "claude/projects"),
    "rev12": ("rev12_make.py", "rev12_score", "claude/projects"),
    "rev12s": ("rev12s_make.py", "rev12s_score", None),
    "rev13": ("rev13_make.py", "rev13_score", "claude/projects"),
    "rev13s": ("rev13s_make.py", "rev13s_score", None),
    "rev9": ("rev9_make.py", "rev9_score", "home/.claude/projects"),
    "rev7": ("rev7_make.py", "rev7_score", "home/.claude/projects"),
    "rev6": ("rev6_make.py", "rev6_score", "cc"),
    "eighth": ("eighth_make.py", "eighth_score", None),
    "seventh": ("seventh_make.py", "seventh_score", None),
    "sixth": ("sixth_make.py", "sixth_score", None),
    "fifth": ("fifth_make.py", "fifth_score", None),
    "fourth": ("fourth_make.py", "fourth_score", None),
    "rev4": ("rev4_make.py", "rev4_score", None),
}


def make(script: str, workdir: Path, cc_dir: str | None):
    r = subprocess.run([sys.executable, str(HERE / script), str(workdir)], capture_output=True, text=True, check=True)
    assert r.returncode == 0, r.stderr
    convs, _ = load_claude_ai(next(workdir.glob("*.zip")))
    if cc_dir and (workdir / cc_dir).is_dir():
        more, _ = load_claude_code(workdir / cc_dir)
        convs += more
    return convs


def skills_for(convs, cfg_dict: dict, mode: str, min_seen: int = 1) -> dict[str, list[str]]:
    """mode: "pre" (only what harvest pre-ticks) or "all" (every candidate ticked)."""
    cfg = parse_config(cfg_dict)
    res = harvest(convs, cfg, None, None, min_seen)
    items = _items_from(res) if mode == "pre" else [cand.item_from_candidate(c, checked=True) for c in res.candidates]
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "out"
        try:
            build(items, cfg, out, out / "skills", today="2026-12-04")
        except Exception:  # noqa: BLE001 - "no accepted rules" is a legitimate empty result here
            return {}
        skills = {}
        for p in sorted((out / "skills").glob("*/SKILL.md")):
            body = p.read_text(encoding="utf-8").split("## Instead of", 1)[0].split("## Source note", 1)[0]
            skills[p.parent.name.removesuffix("-style")] = re.findall(r"^\d+\. (.+)$", body, re.M)
        return skills


def literal_config(convs) -> dict:
    """What `tonebank scopes --write` would put in tonebank.toml, unedited."""
    from tonebank.config import Config
    from tonebank.scopes import suggest_scopes

    found = suggest_scopes(convs, Config())
    if len(found) == 1:  # `scopes` says "one business, scopes are not needed" and writes nothing
        found = []
    return {
        "scopes": {s.name: {"keywords": s.keywords, **({"proper_noun": True} if s.proper_noun else {})} for s in found}
    }


def remap(skills: dict[str, list[str]], lit: dict, truth_cfg: dict) -> dict[str, list[str]]:
    """Rename literal scopes to the truth scope whose keywords they share, so the scorer can read them."""
    out: dict[str, list[str]] = {}
    for name, rules in skills.items():
        kws = [k.lower() for k in lit["scopes"].get(name, {}).get("keywords", [])]
        target = name
        for tname, tv in truth_cfg.get("scopes", {}).items():
            tk = [k.lower() for k in tv.get("keywords", [])]
            if any(a in b or b in a for a in kws for b in tk):
                target = tname
                break
        out.setdefault(target, []).extend(rules)
    return out


def skills_of(name: str, literal: bool = True, min_seen: int = 1, mode: str = "pre") -> dict[str, list[str]]:
    """The skills a set builds, as {scope: [rule text]}, with literal scopes renamed to the truth scopes."""
    script, mod_name, cc = SETS[name]
    mod = importlib.import_module(mod_name)
    with tempfile.TemporaryDirectory() as d:
        convs = make(script, Path(d) / "x", cc)
    if not literal:
        return skills_for(convs, mod.TRUTH["config"], mode, min_seen)
    lit = literal_config(convs)
    return remap(skills_for(convs, lit, mode, min_seen), lit, mod.TRUTH["config"])


def measure(name: str, min_seen: int = 1, cfg_dict: dict | None = None, literal: bool = False) -> dict:
    script, mod_name, cc = SETS[name]
    mod = importlib.import_module(mod_name)
    with tempfile.TemporaryDirectory() as d:
        convs = make(script, Path(d) / "x", cc)
    cfg = cfg_dict if cfg_dict is not None else mod.TRUTH["config"]

    def fix(sk):
        return sk

    if literal:
        lit = literal_config(convs)
        truth_cfg = cfg
        cfg = lit

        def fix(sk):
            return remap(sk, lit, truth_cfg)

    pre = mod.score(fix(skills_for(convs, cfg, "pre", min_seen)))
    allr = mod.score(fix(skills_for(convs, cfg, "all", min_seen)))
    return {"chats": len(convs), "pre": pre, "all": allr}


def fmt(r: dict) -> str:
    pre, allr = r["pre"], r["all"]
    return (
        f"chats={r['chats']}  pre-ticked precision {pre['correct']}/{pre['claims']} ({pre['precision']:.1%})  "
        f"pre-ticked recall {pre['found']}/{pre['planted']} ({pre['recall']:.1%})  "
        f"all-candidates recall {allr['found']}/{allr['planted']} ({allr['recall']:.1%})  "
        f"tick-all precision {allr['correct']}/{allr['claims']} ({allr['precision']:.1%})"
    )


if __name__ == "__main__":
    verbose = "-v" in sys.argv
    literal = "--literal" in sys.argv
    names = [a for a in sys.argv[1:] if not a.startswith("-")] or ["rev5", "rev6"]
    for n in names:
        r = measure(n, literal=literal)
        print(f"{n}{' (literal scopes)' if literal else ''}: {fmt(r)}")
        if verbose:
            print("  pre wrong:", r["pre"]["wrong"])
            print("  pre missed:", r["pre"]["missed"])
            print("  all missed:", r["all"]["missed"])
            print("  all wrong:", r["all"]["wrong"])


def strict_report(name: str, literal: bool = False) -> tuple[list[str], list[str]]:
    """What `harvest` then `build --strict` finds for a set with no edits: (clashes, disputes). Both must be empty."""
    script, mod_name, cc = SETS[name]
    mod = importlib.import_module(mod_name)
    with tempfile.TemporaryDirectory() as d:
        convs = make(script, Path(d) / "x", cc)
    cfg_dict = literal_config(convs) if literal else mod.TRUTH["config"]
    cfg = parse_config(cfg_dict)
    res = harvest(convs, cfg, None, None, 1)
    items = _items_from(res)
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "out"
        try:
            rep = build(items, cfg, out, out / "skills", today="2026-12-04", drafts=res.drafts)
        except Exception:  # noqa: BLE001 - nothing ticked
            return [], []
        return list(rep.clashes), list(rep.disputes)
