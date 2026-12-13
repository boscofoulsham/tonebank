"""Regression tests for the findings of independent review round 1 (REVIEW-1.md, F1-F13) and the two
usefulness additions (claude.ai zips, promotion of rules recurring across scopes).

Each test names its finding. New modules are imported inside the tests so that, against the code before
the fixes, every test fails on its own instead of the whole file failing to import.
"""

import json
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import pytest
from conftest import make_conv

from tonebank import candidates as cand
from tonebank.config import Config

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
SRC_ENV = {"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8", "PATH": os.environ.get("PATH", "")}


def cli(*args, cwd, env=None):
    return subprocess.run(
        [sys.executable, "-m", "tonebank", *args],
        capture_output=True,
        text=True,
        cwd=cwd,
        env=env or SRC_ENV,
        encoding="utf-8",
    )


def tick_all(path: Path) -> None:
    path.write_text(path.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")


def item(scope, task, text, checked=True, seen=2, examples=()):
    return cand.Item(scope, task, text, checked, None, seen, seen, "", examples=list(examples))


def build(tmp_path, items, **kw):
    from tonebank import build as B

    out = tmp_path / "out"
    kw.setdefault("split_by_task", True)
    return B.build(items, kw.pop("cfg", Config()), out, kw.pop("skills_dir", out / "skills"), today="2026-12-03", **kw)


# ------------------------------------------------------------------ F1


SHORT = "Hi Sam, thanks for the order."
LONG = (
    "Hi Sam, thank you so much for your order, we really appreciate it and we will be in touch very soon "
    "with all the details you need about delivery."
)


def test_f1_bundled_data_has_no_longer_example_for_too_long(tmp_path):
    r = cli("harvest", str(EX / "claude-export.zip"), "--config", str(EX / "tonebank.toml"), cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    text = (tmp_path / "tonebank" / "candidates.md").read_text(encoding="utf-8")
    assert "Light rain jacket" not in text


# ------------------------------------------------------------------ F2


def test_f2_claude_code_flag_without_claude_code_installed_warns_and_continues(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    env = {**SRC_ENV, "HOME": str(home)}
    r = cli("harvest", str(EX / "claude-export.zip"), "--claude-code", cwd=tmp_path, env=env)
    assert r.returncode == 0, r.stderr
    assert "warning:" in r.stderr and "continuing without it" in r.stderr
    assert (tmp_path / "tonebank" / "candidates.md").is_file()
    assert "Read 12 conversations" in r.stdout


def test_f2_claude_code_flag_alone_with_no_sources_is_still_an_error(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    r = cli("harvest", "--claude-code", cwd=tmp_path, env={**SRC_ENV, "HOME": str(home)})
    assert r.returncode == 2 and "Traceback" not in r.stderr and not (tmp_path / "tonebank").exists()


def test_f2_explicit_claude_code_dir_that_is_missing_is_an_error(tmp_path):
    r = cli("harvest", str(EX / "claude-export.zip"), "--claude-code-dir", str(tmp_path / "nope"), cwd=tmp_path)
    assert r.returncode == 2 and "not found" in r.stderr


# ------------------------------------------------------------------ F4 and stamp.py


def test_stamp_atomic_write_leaves_no_temp_files_and_survives_failure(tmp_path, monkeypatch):
    from tonebank import stamp

    p = tmp_path / "a" / "f.txt"
    stamp.atomic_write(p, "one")
    stamp.atomic_write(p, b"two")
    assert p.read_text() == "two" and [x.name for x in p.parent.iterdir()] == ["f.txt"]

    def boom(*a, **k):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        stamp.atomic_write(p, "three")
    assert p.read_text() == "two" and [x.name for x in p.parent.iterdir()] == ["f.txt"]


def test_stamp_placeholder_roundtrip():
    from tonebank import stamp

    s = stamp.stamp("head\n" + stamp.PLACEHOLDER + "body\n")
    assert stamp.PLACEHOLDER not in s and stamp.is_unedited(s) and stamp.after_stamp(s) == "body\n"
    assert stamp.after_stamp("no stamp") == "no stamp" and not stamp.is_unedited("no stamp")


# ------------------------------------------------------------------ F5


# ------------------------------------------------------------------ F6


# ------------------------------------------------------------------ F8


def test_f8_marker_regex_is_linear():
    from tonebank.parsers import _MARKER

    t = time.perf_counter()
    _MARKER.match(" " * 200_000 + "x")
    assert time.perf_counter() - t < 0.5


def test_f8_redact_is_fast_on_hostile_input_and_still_redacts():
    from tonebank.redact import MAX_REDACT_CHARS, redact

    t = time.perf_counter()
    redact("a." * 16_000 + "!")
    redact("a" * 100_000 + "@")
    redact("x@" * 50_000)
    # not a speed test: a quadratic pattern would take hours here, so a generous limit still catches it while a busy
    # machine cannot fail it (round 24)
    assert time.perf_counter() - t < 120
    assert redact("write to sam@example.com or see www.crumb.co.uk") == "write to [email] or see [url]"
    assert MAX_REDACT_CHARS >= 10_000


def test_f8_a_long_conversation_title_does_not_hang(tmp_path):
    export = tmp_path / "e"
    export.mkdir()
    conv = make_conv("c1", "a." * 30_000, [("human", "hi"), ("assistant", "hello"), ("human", "No, shorter please.")])
    (export / "conversations.json").write_text(json.dumps([conv]), encoding="utf-8")
    t = time.perf_counter()
    r = cli("harvest", str(export), cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert time.perf_counter() - t < 120  # generous on purpose: only a hang should fail this


# ------------------------------------------------------------------ F9


def test_f9_claude_code_dir_given_as_the_parent_of_projects_is_searched(tmp_path):
    claude = tmp_path / ".claude"
    shutil_copy = __import__("shutil").copytree
    shutil_copy(EX / "claude-code", claude / "projects")
    r = cli("harvest", "--claude-code-dir", str(claude), cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert "Read 1 conversation" in r.stdout


def test_f9_claude_code_dir_without_sessions_gets_a_specific_message(tmp_path):
    (tmp_path / "empty").mkdir()
    r = cli("harvest", "--claude-code-dir", str(tmp_path / "empty"), cwd=tmp_path)
    assert r.returncode == 2 and "no Claude Code sessions found" in r.stderr and "<project>/*.jsonl" in r.stderr


def test_f9_corrupt_zip_says_so(tmp_path):
    (tmp_path / "x.zip").write_text("hello\n")
    r = cli("harvest", str(tmp_path / "x.zip"), cwd=tmp_path)
    assert r.returncode == 2 and "not a valid zip file" in r.stderr and "Traceback" not in r.stderr


# ------------------------------------------------------------------ F10


def test_f10_readme_says_artifacts_are_ignored():
    limits = (ROOT / "README.md").read_text(encoding="utf-8").split("## Limits", 1)[1]
    assert "artifacts are ignored" in limits


def test_f10_tool_use_block_text_is_not_read_as_the_draft():
    from tonebank.parsers import parse_claude_ai_data

    conv = make_conv(
        "c1", "Artifact chat", [("human", "Write an email"), ("assistant", "Here you go"), ("human", "Shorter")]
    )
    conv["chat_messages"][1]["text"] = ""
    conv["chat_messages"][1]["content"] = [
        {"type": "text", "text": "Here you go"},
        {"type": "tool_use", "name": "artifacts", "input": {"content": "SECRET ARTIFACT BODY"}},
    ]
    (c,), _ = parse_claude_ai_data([conv])
    assert [t.text for t in c.turns] == ["Write an email", "Here you go", "Shorter"]


# ------------------------------------------------------------------ F11


def test_f11_example_zip_is_stored_and_regenerates_identically(tmp_path):
    r = subprocess.run([sys.executable, str(EX / "make_example.py"), str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "claude-export.zip").read_bytes() == (EX / "claude-export.zip").read_bytes()
    with zipfile.ZipFile(EX / "claude-export.zip") as z:
        assert {i.compress_type for i in z.infolist()} == {zipfile.ZIP_STORED}


# ------------------------------------------------------------------ F12


def test_f12_readme_says_keywords_are_published_in_the_description():
    assert "written into the skill description" in (ROOT / "README.md").read_text(encoding="utf-8")


# ------------------------------------------------------------------ claude.ai zips


def test_zip_no_zip_flag_on_the_cli(tmp_path):
    cli("harvest", str(EX / "claude-export.zip"), "--config", str(EX / "tonebank.toml"), cwd=tmp_path)
    tick_all(tmp_path / "tonebank" / "candidates.md")
    assert cli("build", "--no-zip", "--config", str(EX / "tonebank.toml"), cwd=tmp_path).returncode == 0
    assert not (tmp_path / "tonebank" / "zips").exists()
