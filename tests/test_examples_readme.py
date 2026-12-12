import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

from tonebank import __version__
from tonebank.parsers import load_claude_ai, load_claude_code

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
# built from fragments so this file does not itself contain the words it forbids
FORBIDDEN = [
    "mo" + "tily",
    "brook" + "hold",
    "ma" + "sh",
    "fel" + "ix",
    "roll" + " well",
    "tender" + "brief",
    "care " + "home",
    "fert" + "ility",
]


def test_example_zip_matches_folder():
    with zipfile.ZipFile(EX / "claude-export.zip") as zf:
        assert sorted(zf.namelist()) == ["conversations.json", "users.json"]
        assert zf.read("conversations.json").decode() == (EX / "claude-export" / "conversations.json").read_text(
            encoding="utf-8"
        )
    zipped, _ = load_claude_ai(EX / "claude-export.zip")
    folder, _ = load_claude_ai(EX / "claude-export")
    assert [c.id for c in zipped] == [c.id for c in folder] and len(zipped) == 12


def test_example_generator_is_reproducible(tmp_path):
    # F11: stored (uncompressed) entries make the zip byte-identical on every Python build
    r = subprocess.run([sys.executable, str(EX / "make_example.py"), str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "claude-export.zip").read_bytes() == (EX / "claude-export.zip").read_bytes()
    with zipfile.ZipFile(EX / "claude-export.zip") as z:
        assert {i.compress_type for i in z.infolist()} == {zipfile.ZIP_STORED}
    for rel in ("claude-export/conversations.json", "claude-code/-home-dev-booking-page/5c0a-demo-session.jsonl"):
        assert (tmp_path / rel).read_bytes() == (EX / rel).read_bytes()


def test_example_claude_code_session_has_noise_that_is_skipped():
    convs, warnings = load_claude_code(EX / "claude-code")
    assert len(convs) == 1 and len(warnings) == 1 and "malformed" in warnings[0]
    texts = " ".join(t.text for t in convs[0].turns)
    assert "injected context" not in texts and "Subagent prompt" not in texts


def test_example_export_shape_is_what_the_parser_documents():
    data = json.loads((EX / "claude-export" / "conversations.json").read_text(encoding="utf-8"))
    assert isinstance(data, list) and len(data) == 12
    for c in data:
        assert {"uuid", "name", "created_at", "chat_messages"} <= set(c)
        assert all(m["sender"] in ("human", "assistant") for m in c["chat_messages"])


def test_no_forbidden_words_anywhere_in_the_repo():
    hits = []
    roots = [
        "README.md",
        "CHANGELOG.md",
        "LICENSE",
        "pyproject.toml",
        ".gitignore",
        "src",
        "tests",
        "examples",
        ".github",
    ]
    for name in roots:
        base = ROOT / name
        if not base.exists():
            continue
        for p in [base] if base.is_file() else base.rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts or p.suffix in (".pyc",):
                continue
            if p.suffix == ".zip":
                with zipfile.ZipFile(p) as zf:
                    text = " ".join(zf.read(n).decode("utf-8", "ignore") for n in zf.namelist()).lower()
            else:
                text = p.read_text(encoding="utf-8", errors="ignore").lower()
            hits += [(str(p.relative_to(ROOT)), w) for w in FORBIDDEN if w in text]
    assert hits == []


def test_readme_real_output_is_what_the_demo_prints(tmp_path):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    block = re.search(r"## Real output.*?```text\n(.*?)\n```", readme, re.S).group(1)
    r = subprocess.run(
        [sys.executable, "-m", "tonebank", "demo"],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        encoding="utf-8",
        env={"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin"},
    )
    assert r.returncode == 0, r.stderr
    actual = r.stdout.split("\n")
    chunks = [c.split("\n") for c in re.split(r"\n\.\.\.\n", block)]
    pos = 0
    for chunk in chunks:
        chunk = [ln for ln in chunk if ln != "..."] if chunk == ["..."] else chunk
        found = next((i for i in range(pos, len(actual) - len(chunk) + 1) if actual[i : i + len(chunk)] == chunk), None)
        assert found is not None, f"README block not found verbatim in demo output:\n{chunk[:3]}"
        pos = found + len(chunk)


def test_readme_has_required_sections_and_links():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for h in (
        "## Why",
        "## Real output",
        "## Quickstart",
        "## Usage",
        "## Configuration",
        "## How it works",
        "## Limits",
        "## Contributing",
        "## License",
    ):
        assert h in readme, h
    assert "Try it before it's published" in readme
    assert (
        len(re.findall(r"github\.com/anthropics/claude-code/issues/\d+|news\.ycombinator\.com/item\?id=\d+", readme))
        >= 2
    )


def test_versions_agree():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f'version = "{__version__}"' in pyproject
    assert f"## {__version__}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "Copyright (c) 2026 Bosco Foulsham" in (ROOT / "LICENSE").read_text(encoding="utf-8")


def test_agent_guide_is_one_text_everywhere():
    guide = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert (ROOT / "src" / "tonebank" / "guide.md").read_text(encoding="utf-8") == guide
    r = subprocess.run(
        [sys.executable, "-m", "tonebank", "guide"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin"},
    )
    assert r.returncode == 0 and r.stdout == guide
    low = guide.lower()
    for rule in ("latest explicit statement on a point wins", "narrower rule scopes", "retraction removes", "ask"):
        assert rule in low


def test_readme_numbers_are_the_measured_ones():
    sys.path.insert(0, str(ROOT / "tests"))
    import test_lossless as T
    import test_review21 as R

    from tonebank.harvest import harvest

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    rows = {}
    for fix in ("review19", "review20", "review21"):
        chats = sentences = lines = 0
        for name in "abk" if fix == "review21" else "abc":
            convs, cfg = R.load(name) if fix == "review21" else T.load(fix, name)
            res = harvest(convs, cfg)
            chats += res.conversations
            sentences += res.sentences
            lines += len(res.lines)
        rows[fix] = (chats, sentences, lines)
    c, s_, ln = rows["review19"]
    assert f"| Review 19 data (sets a, b, c) | {c} | {s_} | {ln} | 0 | 126 | 0 |" in readme
    c, s_, ln = rows["review20"]
    assert f"| Review 20 data (sets a, b, c) | {c} | {s_} | {ln} | 0 | 133 | 0 |" in readme
    c, s_, ln = rows["review21"]
    assert f"| Review 21 data (sets a, b, k) | {c} | {s_} | {ln} | 0 | 284 (every sentence) | 0 |" in readme
    assert s_ == 284 and "all 284 are lines now" in readme
    import test_review22 as R22

    c = s_ = ln = 0
    for name in "abk":
        convs, cfg = R22._load(name)
        res = harvest(convs, cfg)
        c, s_, ln = c + res.conversations, s_ + res.sentences, ln + len(res.lines)
    assert f"| Review 22 data (sets a, b, k) | {c} | {s_} | {ln} | 0 | 256 (every occurrence) | 0 |" in readme
    import test_review23 as R23

    c = s_ = ln = 0
    for name in "abk":
        convs, cfg = R23._load(name)
        res = harvest(convs, cfg)
        c, s_, ln = c + res.conversations, s_ + res.sentences, ln + len(res.lines)
    assert f"| Review 23 data (sets a, b, k) | {c} | {s_} | {ln} | 0 | 202 (every occurrence) | 0 |" in readme


def test_readme_and_guide_describe_the_present_contract_and_no_removed_features():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    guide = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    for word in (
        "every sentence you wrote",
        "Nothing is left out",
        "No conflict check",
        "--keep-all",
        "--since",
        "a34a991",
        "ccd7bcf",
        "19b69f9",
        "14 of 14",
        "60 of 60",
        "13 of 13",
        "41 of 41",
    ):
        assert word in readme, word
    for word in ("kind: ban", "kind: release", "kind: mention", "pre-tick", "--strict", "--no-examples"):
        assert word not in readme and word not in guide, word
    for word in ("anywhere", "same kind of writing", "names no kind", "said 3 times", "(estimated)", "Ask when"):
        assert word in guide, word
    assert "recall" not in readme.lower() and "precision" not in readme.lower()
