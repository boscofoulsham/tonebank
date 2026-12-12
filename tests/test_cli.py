import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tonebank import __version__
from tonebank.cli import main

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}


def cli(*args, cwd=None):
    """Run the real CLI as a subprocess (stdout is a pipe, not a TTY)."""
    return subprocess.run(
        [sys.executable, "-m", "tonebank", *args], capture_output=True, text=True, cwd=cwd, env=ENV, encoding="utf-8"
    )


def tick_all(path):
    path.write_text(path.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")


# ---------------------------------------------------------------- end to end (real binary)


def test_e2e_harvest_build_flow(tmp_path):
    r = cli(
        "harvest",
        str(EX / "claude-export.zip"),
        "--claude-code-dir",
        str(EX / "claude-code"),
        "--config",
        str(EX / "tonebank.toml"),
        cwd=tmp_path,
    )
    assert r.returncode == 0, r.stderr
    assert "Read 13 conversations (12 claude.ai, 1 Claude Code)." in r.stdout
    cand = tmp_path / "tonebank" / "candidates.md"
    text = cand.read_text(encoding="utf-8")
    assert "- [ ] Stop opening with 'I hope this finds you well'. <!-- id:" in text  # every sentence, none ticked
    assert not [ln for ln in text.splitlines() if ln.startswith("- [x]")] and "### Topic" not in text
    assert "## Scope: bakery" in text and "## Scope: bike-shop" in text
    assert not (tmp_path / "tonebank" / "skills").exists()  # nothing built until asked
    # every box unticked -> build refuses clearly
    cand.write_text(cand.read_text(encoding="utf-8").replace("- [x]", "- [ ]"), encoding="utf-8")
    r = cli("build", "--config", str(EX / "tonebank.toml"), cwd=tmp_path)
    assert r.returncode == 2 and "no accepted rules" in r.stderr and "Traceback" not in r.stderr
    tick_all(cand)
    r = cli("build", "--config", str(EX / "tonebank.toml"), cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    skill = tmp_path / "tonebank" / "skills" / "bakery-style" / "SKILL.md"
    assert skill.is_file() and "I hope this finds you well" in skill.read_text(encoding="utf-8")
    again = cli("build", "--config", str(EX / "tonebank.toml"), cwd=tmp_path)
    assert again.returncode == 0 and "No changes" in again.stdout
    r = cli("build", "--check", "--config", str(EX / "tonebank.toml"), cwd=tmp_path)
    assert r.returncode == 0
    s = cli("stats", cwd=tmp_path)
    assert s.returncode == 0 and "Built skills: 3" in s.stdout


def test_e2e_demo_output_and_files(tmp_path):
    r = cli("demo", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert "== tonebank-demo/skills/bakery-style/SKILL.md ==" in r.stdout
    assert "name: bakery-style" in r.stdout and "Stop opening with 'I hope this finds you well'." in r.stdout
    assert "\x1b[" not in r.stdout  # no colour codes when piped
    assert (tmp_path / "tonebank-demo" / "STYLE.md").is_file()
    again = cli("demo", cwd=tmp_path)
    assert again.returncode == 2 and "not empty" in again.stderr


def test_e2e_json_outputs(tmp_path):
    r = cli("harvest", str(EX / "claude-export.zip"), "--config", str(EX / "tonebank.toml"), "--json", cwd=tmp_path)
    data = json.loads(r.stdout)
    assert data["stats"]["conversations"] == 12 and data["lines"] and data["written"] is True
    tick_all(tmp_path / "tonebank" / "candidates.md")
    b = json.loads(cli("build", "--json", "--config", str(EX / "tonebank.toml"), cwd=tmp_path).stdout)
    assert "bakery-style" in b["skills"] and b["conflicts"] == []
    st = json.loads(cli("stats", "--json", cwd=tmp_path).stdout)
    assert st["ticked"] == st["lines"] > 0


def test_e2e_no_colour_even_with_colour_env(tmp_path):
    env = {**ENV, "FORCE_COLOR": "1", "CLICOLOR_FORCE": "1"}
    r = subprocess.run(
        [sys.executable, "-m", "tonebank", "--help"], capture_output=True, text=True, env=env, cwd=tmp_path
    )
    assert "\x1b[" not in r.stdout


# ---------------------------------------------------------------- help / version on every command


@pytest.mark.parametrize("cmd", [[], ["harvest"], ["build"], ["stats"], ["demo"]])
def test_help_and_version_everywhere(cmd, capsys):
    for flag, needle in (("--help", "usage:"), ("--version", __version__)):
        with pytest.raises(SystemExit) as e:
            main([*cmd, flag])
        assert e.value.code == 0
        assert needle in capsys.readouterr().out


def test_help_documents_exit_codes(capsys):
    with pytest.raises(SystemExit):
        main(["build", "--help"])
    out = capsys.readouterr().out
    assert "exit codes" in out and "--force" in out and "--dry-run" in out


def test_no_command_prints_help_and_exits_2(capsys):
    assert main([]) == 2
    assert "usage:" in capsys.readouterr().out


def test_unknown_flag_is_exit_2(capsys):
    with pytest.raises(SystemExit) as e:
        main(["harvest", "--nope"])
    assert e.value.code == 2


# ---------------------------------------------------------------- in-process behaviour


@pytest.fixture
def work(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def harvest_args(*extra):
    return ["harvest", str(EX / "claude-export.zip"), "--config", str(EX / "tonebank.toml"), *extra]


def test_harvest_refuses_to_clobber_existing_file(work, capsys):
    assert main(harvest_args()) == 0
    path = work / "tonebank" / "candidates.md"
    path.write_text("MY EDITS\n")
    assert main(harvest_args()) == 2
    assert "already exists" in capsys.readouterr().err
    assert path.read_text() == "MY EDITS\n"
    assert main(harvest_args("--dry-run")) == 0
    assert path.read_text() == "MY EDITS\n"
    assert "Dry run" in capsys.readouterr().out
    assert main(harvest_args("--force")) == 0
    assert path.read_text() != "MY EDITS\n"


def test_harvest_merge_keeps_ticks(work, capsys):
    main(harvest_args())
    path = work / "tonebank" / "candidates.md"
    text = path.read_text()
    first = next(ln for ln in text.splitlines() if ln.startswith("- [ ]"))
    path.write_text(text.replace(first, first.replace("- [ ]", "- [x]").replace("I hope", "I really hope"), 1))
    assert main(harvest_args("--merge")) == 0
    out = capsys.readouterr().out
    assert "Merged with the existing file" in out
    assert first.replace("- [ ]", "- [x]").replace("I hope", "I really hope").split(" <!--")[0] in path.read_text()


def test_harvest_dry_run_writes_nothing(work, capsys):
    assert main(harvest_args("--dry-run")) == 0
    assert not (work / "tonebank").exists()
    assert "would write" in capsys.readouterr().out


def test_harvest_filters_and_errors(work, capsys):
    assert main(harvest_args("--scope", "bakery", "--out", "o1")) == 0
    text = (work / "o1" / "candidates.md").read_text()
    assert "bike-shop" not in text and "bakery" in text
    assert main(harvest_args("--scope", "nope", "--out", "o2")) == 2
    assert "unknown scope" in capsys.readouterr().err
    assert main(harvest_args("--since", "yesterday", "--out", "o2")) == 2
    assert main(harvest_args("--since", "2030-01-01", "--out", "o2")) == 2
    assert "no conversations" in capsys.readouterr().err
    assert main(["harvest", "--out", "o2"]) == 2
    assert "give a source" in capsys.readouterr().err
    assert main(["harvest", "missing.zip", "--out", "o2"]) == 2
    assert main(["harvest", str(EX / "claude-export.zip"), "--config", "missing.toml", "--out", "o2"]) == 2
    assert not (work / "o2").exists()


def test_harvest_redact_name_flag(work):
    assert main(harvest_args("--redact-name", "Crumb", "--out", "o")) == 0
    assert "Crumb" not in (work / "o" / "candidates.md").read_text()


def test_harvest_text_transcript_and_multiple_sources(work, capsys):
    t = work / "chat.md"
    t.write_text(
        "User: write an email\nAssistant: Dear Sir, I hope this finds you well.\nUser: Too formal.\nAssistant: Hi.\n"
    )
    assert main(["harvest", str(t), str(EX / "claude-export.zip"), "--out", "o"]) == 0
    out = capsys.readouterr().out
    assert "13 conversations" in out and "1 transcript" in out


def test_harvest_claude_code_default_dir_missing(work, monkeypatch, capsys):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(work / "nowhere"))
    assert main(["harvest", "--claude-code", "--out", "o"]) == 2
    assert "not found" in capsys.readouterr().err


def test_build_conflict_exit_1_and_force(work, capsys):
    main(harvest_args())
    tick_all(work / "tonebank" / "candidates.md")
    skills = work / "mine"
    (skills / "bakery-style").mkdir(parents=True)
    keep = skills / "bakery-style" / "SKILL.md"
    keep.write_text("---\nname: bakery-style\ndescription: mine\n---\nhand-made\n")
    argv = ["build", "--config", str(EX / "tonebank.toml"), "--skills-dir", str(skills)]
    assert main(argv) == 1
    err = capsys.readouterr().err
    assert "Refusing to overwrite" in err and str(keep) in err
    assert keep.read_text().endswith("hand-made\n")
    assert main([*argv, "--force"]) == 0
    assert "hand-made" not in keep.read_text()


def test_build_check_and_dry_run(work, capsys):
    main(harvest_args())
    tick_all(work / "tonebank" / "candidates.md")
    base = ["build", "--config", str(EX / "tonebank.toml")]
    assert main([*base, "--dry-run"]) == 0
    assert "Would write" in capsys.readouterr().out and not (work / "tonebank" / "skills").exists()
    assert main([*base, "--check"]) == 1
    assert "out of date" in capsys.readouterr().err
    assert main(base) == 0
    capsys.readouterr()
    assert main([*base, "--check"]) == 0


def test_build_prune_flow(work, capsys):
    main(harvest_args())
    cand = work / "tonebank" / "candidates.md"
    tick_all(cand)
    base = ["build", "--config", str(EX / "tonebank.toml")]
    main(base)
    text = cand.read_text()
    cand.write_text(text.replace("- [x]", "- [ ]").replace("- [ ] Too salesy.", "- [x] Too salesy.", 1))
    capsys.readouterr()
    assert main(base) == 0
    assert "still active; run with --prune" in capsys.readouterr().out
    assert main([*base, "--prune"]) == 0
    assert "Removed" in capsys.readouterr().out


def test_build_missing_candidates(work, capsys):
    assert main(["build"]) == 2
    assert "run `tonebank harvest` first" in capsys.readouterr().err


def test_build_polish_without_key(work, monkeypatch, capsys):
    main(harvest_args())
    tick_all(work / "tonebank" / "candidates.md")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert main(["build", "--polish", "--config", str(EX / "tonebank.toml")]) == 2
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err
    assert not (work / "tonebank" / "skills").exists()


def test_build_polish_with_mock(work, monkeypatch):
    from tonebank import polish

    main(harvest_args())
    tick_all(work / "tonebank" / "candidates.md")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    sent = []

    def fake(payload, key):
        rules = json.loads(payload["messages"][0]["content"])
        sent.append(rules)
        return {"content": [{"type": "text", "text": json.dumps([f"POLISHED {r}" for r in rules])}]}

    monkeypatch.setattr(polish, "_post", fake)
    assert main(["build", "--polish", "--model", "test-model", "--config", str(EX / "tonebank.toml")]) == 0
    assert len(sent) == 3  # one call per skill, free-text rules only
    assert "POLISHED " in (work / "tonebank" / "skills" / "bakery-style" / "SKILL.md").read_text()


def test_no_network_without_polish(work, monkeypatch):
    import socket

    def deny(*a, **k):
        raise AssertionError("network used")

    monkeypatch.setattr(socket, "socket", deny)
    monkeypatch.setattr(socket, "create_connection", deny)
    main(harvest_args())
    tick_all(work / "tonebank" / "candidates.md")
    assert main(["build", "--config", str(EX / "tonebank.toml")]) == 0
    assert main(["stats"]) == 0


def test_stats_text_and_missing(work, capsys):
    assert main(["stats"]) == 2
    main(harvest_args())
    capsys.readouterr()
    assert main(["stats"]) == 0
    out = capsys.readouterr().out
    assert "Harvested 12 conversations" in out and "Said most often:" in out and "Built skills: 0" in out


def test_demo_in_process(work, capsys):
    assert main(["demo", "--out", "d"]) == 0
    assert (work / "d" / "skills" / "bakery-style" / "SKILL.md").is_file()
    assert main(["demo", "--out", "d"]) == 2
    (work / "file").write_text("x")
    assert main(["demo", "--out", "file"]) == 2


def test_utf8_output_survives_ascii_stdout(work):
    r = subprocess.run(
        [sys.executable, "-m", "tonebank", "demo", "--out", "d"],
        capture_output=True,
        cwd=work,
        env={**ENV, "PYTHONIOENCODING": "ascii", "LC_ALL": "C"},
    )
    assert r.returncode == 0


def test_unreadable_candidates_is_an_error_not_a_traceback(work, capsys):
    (work / "tonebank").mkdir()
    (work / "tonebank" / "candidates.md").write_bytes(b"\xff\xfe\x00bad")
    assert main(["stats"]) == 2
    assert "Traceback" not in capsys.readouterr().err


def test_closed_pipe_is_quiet(work):
    code = (
        "import sys, tonebank.cli as c\n"
        "def boom(args):\n"
        "    raise BrokenPipeError()\n"
        "c.cmd_demo = boom\n"
        "sys.exit(c.main(['demo']))\n"
    )
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=ENV, cwd=work)
    assert r.returncode == 0 and r.stderr == ""


def test_unusable_source_still_shows_warnings(work, capsys):
    (work / "w.json").write_text('[{"uuid": "a", "chat_messages": null}]')
    assert main(["harvest", "w.json", "--out", "o"]) == 2
    err = capsys.readouterr().err
    assert "no chat_messages" in err and "no conversations to read" in err


# ---------------------------------------------------------------- the list, not a reading


R20 = Path(__file__).parent / "fixtures" / "review20"


def test_a_listed_name_is_never_printed_by_harvest_or_scopes(tmp_path, capsys):
    src = [str(R20 / "b" / "export.zip"), str(R20 / "c" / "transcripts")]
    cfg = str(R20 / "b" / "tonebank.toml")
    assert main(["scopes", *src, "--config", cfg]) == 0
    assert main(["harvest", *src, "--config", cfg, "--out", str(tmp_path / "o")]) == 0
    assert main(["scopes", *src, "--config", cfg, "--json"]) == 0
    assert main(["harvest", *src, "--config", cfg, "--out", str(tmp_path / "o2"), "--json"]) == 0
    seen = capsys.readouterr()
    for name in ("Corvin", "Isaura", "Delphine"):
        assert name not in seen.out and name not in seen.err
    assert "[name] looks like a client of Lanternmoth" in seen.out  # the message is still there, redacted


def test_harvest_ticks_nothing_and_says_so(tmp_path, capsys):
    out = tmp_path / "o"
    assert (
        main(
            ["harvest", str(R20 / "b" / "export.zip"), "--config", str(R20 / "b" / "tonebank.toml"), "--out", str(out)]
        )
        == 0
    )
    text = (out / "candidates.md").read_text(encoding="utf-8")
    assert not [ln for ln in text.splitlines() if ln.startswith("- [x]")]
    said = capsys.readouterr().out
    assert "Nothing is ticked" in said and "Listed 94 lines from 127 sentences" in said
    assert main(["build", "--out", str(out), "--config", str(R20 / "b" / "tonebank.toml")]) == 2


def test_nothing_is_left_out_and_the_old_flag_changes_nothing(tmp_path, capsys):
    c = str(R20 / "c" / "transcripts")
    cfg = str(R20 / "c" / "tonebank.toml")
    assert main(["harvest", c, "--config", cfg, "--out", str(tmp_path / "a")]) == 0
    assert main(["harvest", c, "--config", cfg, "--out", str(tmp_path / "b"), "--keep-all"]) == 0
    a = (tmp_path / "a" / "candidates.md").read_text(encoding="utf-8")
    assert a == (tmp_path / "b" / "candidates.md").read_text(encoding="utf-8")
    assert a.count("\n- [ ] ") == 21 and "Nothing is left out" in capsys.readouterr().out
    assert main(["harvest", c, "--config", cfg, "--out", str(tmp_path / "c"), "--since", "2026-01-01"]) == 2  # undated


def test_the_ticked_line_is_what_the_skill_says(tmp_path):
    out = tmp_path / "o"
    cfg = str(R20 / "b" / "tonebank.toml")
    assert main(["harvest", str(R20 / "b" / "export.zip"), "--config", cfg, "--out", str(out)]) == 0
    cand = out / "candidates.md"
    text = cand.read_text(encoding="utf-8")
    first = next(ln for ln in text.splitlines() if ln.startswith("- [ ] "))
    cand.write_text(text.replace(first, "- [x] Keep every note under 90 words.", 1), encoding="utf-8")
    assert main(["build", "--out", str(out), "--config", cfg]) == 0
    skill = next((out / "skills").glob("*/SKILL.md")).read_text(encoding="utf-8")
    assert "1. Keep every note under 90 words." in skill and "Instead of" not in skill
