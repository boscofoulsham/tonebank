"""Fixes after the round 23 review: names you list are always replaced (also across a full stop or a line break), the
other redactions are a best-effort net with measured rates, ordinary strings are never changed, every file in a folder is
read or named in a warning, scopes list every business they find, `build` never drops a ticked line, and the texts say
what the code does. Invented data only."""

import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

import pytest

from tonebank import parsers
from tonebank.cli import main
from tonebank.config import Config, load_config, parse_config
from tonebank.harvest import harvest
from tonebank.models import longest_copies
from tonebank.redact import redact
from tonebank.scopes import suggest_scopes

sys.path.insert(0, str(Path(__file__).parent))
import review23_variants as V  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIX = Path(__file__).parent / "fixtures" / "review23"


def chat(uid, texts, name="Quarry note", start="2026-03-01T10:00:00Z", msg_uuid=True):
    msgs = []
    for i, t in enumerate(texts):
        m = {"sender": "human", "text": t, "created_at": start}
        if msg_uuid:
            m["uuid"] = f"{uid}-h{i}"
        msgs += [m, {"sender": "assistant", "text": "Ok.", "created_at": start}]
    c = {"name": name, "created_at": start, "chat_messages": msgs}
    if uid:
        c["uuid"] = uid
    return c


def lines_of(tmp_path, *sources, extra=()):
    out = tmp_path / "out"
    code = main(["harvest", *map(str, sources), "--out", str(out), "--force", *extra])
    text = (out / "candidates.md").read_text(encoding="utf-8") if (out / "candidates.md").exists() else ""
    return code, re.findall(r"^- \[ \] (.*?) <!-- id:", text, re.M)


# ------------------------------------------------------------------ the reviewer's data: every occurrence listed


def _load(name):
    d = FIX / name
    if name == "a":
        convs = parsers.load_source(d / "inbox")[0] + parsers.load_source(d / "export-sept.zip")[0]
        convs += parsers.load_claude_code(d / "claude-projects")[0]
    elif name == "b":
        convs = parsers.load_source(d / "drevaline-export.zip")[0] + parsers.load_source(d / "old")[0]
        convs += parsers.load_claude_code(d / "cc")[0]
    else:
        convs = parsers.load_source(d / "export.zip")[0] + parsers.load_source(d / "transcripts")[0]
        convs += parsers.load_claude_code(d / "claude-code")[0]
    return convs, load_config(d / f"{name}.toml")


def test_every_occurrence_of_the_review_23_data_is_listed_exactly_in_its_scope_with_its_date():
    truth = json.loads((FIX / "truth.json").read_text(encoding="utf-8"))
    lines = {}
    for name in "abk":
        convs, cfg = _load(name)
        for ln in harvest(convs, cfg).lines:
            lines[(name, ln.scope, ln.text)] = ln
    rows = [t for t in truth if not t["copy"]]
    assert len(rows) == 202
    missing = [t["expected"] for t in rows if (t["set"], t["scope"], " ".join(t["expected"].split())) not in lines]
    assert not missing, missing[:5]
    for t in rows:
        ln = lines[(t["set"], t["scope"], " ".join(t["expected"].split()))]
        want = t["date"] if t["date"] else ""
        assert want in ln.dates or any(d.startswith(want[:10]) for d in ln.dates), (t["expected"], want, ln.dates)


def test_set_k_gets_a_scope_for_each_of_its_13_businesses():
    convs, cfg = _load("k")
    found = suggest_scopes(convs, None)
    names = {kw for sg in found for kw in sg.keywords}
    wanted = {kw for kws in cfg.scopes.values() for kw in kws}
    assert len(wanted) == 13 and wanted <= names, sorted(wanted - names)


# ------------------------------------------------------------------ redaction: listed names are exact, the rest is measured


def _probe():
    """The reviewer's variants through `harvest`: (leaks of stated variants, changed keepers, per-kind counts)."""
    names = V.NAMES
    convs = []
    for i, (_cat, _kind, text, _sec) in enumerate(V.V):
        for prefix, label in (("n", f"case {i:03d}"), ("t", "")):
            raw = chat(f"{prefix}{i}", [text], name=label, start="2026-05-01T10:00:00Z")
            convs += parsers.parse_claude_ai_data([raw])[0]
    res = harvest(convs, Config(redact_names=names))
    by_chat, by_text = {}, {}
    for ln in res.lines:
        for c in ln.chats:
            by_chat.setdefault(c, []).append(ln.text)
            if not c.startswith("case "):
                by_text.setdefault(ln.text, set()).add(c)
    stats = {}
    bad = []
    for i, (cat, kind, text, sec) in enumerate(V.V):
        lines = by_chat.get(f"case {i:03d}", [])
        outs = list(lines) + [t for ln in lines for t in by_text.get(ln, ())]
        joined = V.fold(" | ".join(outs))
        s = stats.setdefault((cat, kind), [0, 0])
        s[0] += 1
        if kind == "keep":
            leaked = lines != [" ".join(text.split())]
        else:
            leaked = any(V.fold(x) and V.fold(x) in joined for x in sec)
        if leaked:
            s[1] += 1
            bad.append((cat, kind, text, outs))
    return stats, bad


def test_the_reviewers_295_stated_variants_names_never_leak_and_the_30_keepers_are_unchanged():
    """Round 24 narrowed the best-effort net (precision first), so some stated forms of streets and amounts now leak:
    the count is pinned here and quoted in the README. Listed names and the 30 keepers stay exact."""
    stats, bad = _probe()
    stated = sum(n for (c, k), (n, b) in stats.items() if k == "stated")
    assert stated == 295 and stats[("keep", "keep")][0] == 30
    assert [b for b in bad if b[1] == "keep" or (b[0] == "name" and b[1] == "stated")] == []
    assert sum(b for (c, k), (n, b) in stats.items() if k == "stated") == 13


def test_every_listed_name_is_replaced_in_every_form_and_across_breaks():
    names = ["Wendeline J. Quabbenhurst", "Pellavine Vashby-Crane", "Ottwin Quaßmeyer", "Ilvessa D'Arcavel"]
    cfg = Config(redact_names=names)
    text = (
        "Thank Wendeline J.\nQuabbenhurst for the samples. Regards,\nPellavine\nVashby-Crane\n"
        "OTTWIN QUAẞMEYER and Ilvessa DʼArcavel and Ilvessa D’ Arcavel."
    )
    convs = parsers.parse_claude_ai_data([chat("c1", [text])])[0]
    out = " ".join(ln.text for ln in harvest(convs, cfg).lines)
    for part in ("Wendeline", "Quabbenhurst", "Pellavine", "Vashby", "Ottwin", "Ilvessa", "Arcavel"):
        assert part.lower() not in out.lower(), (part, out)
    assert out.count("[name]") == 5


def test_invisible_characters_inside_a_listed_name_do_not_hide_it():
    cfg = Config(redact_names=["Wendeline Quabbenhurst"])
    for text in (
        "Thank Wendeline Quabben\u200bhurst.",
        "Thank Wen\u00addeline Quabbenhurst.",
        "Thank Wendeline\u2060 Quabbenhurst.",
    ):
        convs = parsers.parse_claude_ai_data([chat("c1", [text])])[0]
        out = harvest(convs, cfg).lines[0].text
        assert out == "Thank [name].", (text, out)


def test_long_text_is_cut_into_chunks_at_white_space_of_any_kind(monkeypatch):
    import tonebank.harvest as H

    seen = []
    real = H.redact_patterns
    monkeypatch.setattr(H, "redact_patterns", lambda t: seen.append(t) or real(t))
    text = "ab\n" * 4000
    assert H._redact(text, None).startswith("ab\nab\n")
    assert len(seen) > 2 and all(c[-1].isspace() for c in seen[:2])


def test_a_web_address_with_any_scheme_is_replaced():
    assert redact("See ftp://files.example.com/a today.") == "See [url] today."
    assert redact("See sftp://host.example.com today.") == "See [url] today."


@pytest.mark.parametrize(
    "text",
    [
        "Export videos at 1080p.",
        "Use 720p for previews.",
        "Our V8 4WD tours start at nine.",
        "Use the A4 2PP layout.",
        "Send the logo.ai file.",
        "Rename main.cc today.",
        "Save it as model.pt please.",
        "Park on Level 4 Car Park.",
        "Go to Floor 3 Example Street Fair.",
    ],
)
def test_ordinary_strings_are_not_changed(text):
    assert redact(text) == text


def test_cheap_clearly_wrong_cases_are_fixed():
    assert redact("It costs 12 500 € now.") == "It costs [amount] now."
    assert redact("It costs £1 000 000 now.") == "It costs [amount] now."
    assert redact("Budget £5–10 now.") == "Budget [amount] now."
    assert redact("Ship to 3 St. Example Lane.") == "Ship to [address]."
    assert redact("Ring 07 700 900 461 now.") == "Ring [phone] now."
    assert redact("Ring 020-7946-0018 now.") == "Ring [phone] now."


def test_white_space_is_not_collapsed_before_the_patterns_run(tmp_path):
    src = tmp_path / "a.md"
    src.write_text("User: Cost is £5 000 and 12 500 €.\nAssistant: Ok.\n", encoding="utf-8")
    assert lines_of(tmp_path, src)[1] == ["Cost is [amount] and [amount]."]


def test_readme_gives_the_measured_rates_of_the_review_23_set():
    stats, _ = _probe()
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    stated = sum(n for (c, k), (n, b) in stats.items() if k == "stated")
    leaks = sum(b for (c, k), (n, b) in stats.items() if k == "stated")
    unstated = sum(n for (c, k), (n, b) in stats.items() if k == "unstated")
    missed = sum(b for (c, k), (n, b) in stats.items() if k == "unstated")
    keep_n, keep_bad = stats[("keep", "keep")]
    assert f"{leaks} of {stated}" in readme and f"{keep_bad} of the {keep_n} ordinary strings" in readme
    assert f"{missed} of the {unstated} forms" in readme


def test_the_readme_lists_exactly_the_endings_the_code_treats_as_a_web_address():
    from tonebank.redact import _TLDS

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    m = re.search(r"<!-- endings -->(.*?)<!-- /endings -->", readme, re.S)
    assert m, "the README must list the bare web address endings between <!-- endings --> markers"
    listed = set(re.findall(r"`\.([a-z.]+)`", m.group(1)))
    assert listed == set(_TLDS)  # .org and .net only after a word such as `website`
    for ending in (
        "ai",
        "cc",
        "pt",
        "pl",
        "me",
        "studio",
        "blog",
        "us",
        "ly",
        "info",
        "email",
        "io",
        "app",
        "dev",
        "co",
    ):
        assert ending not in _TLDS


# ------------------------------------------------------------------ loaders: every file is read or named


def _export(path, uid, text, start="2026-03-01T10:00:00Z"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([chat(uid, [text], start=start)]), encoding="utf-8")


def test_a_zip_inside_a_folder_and_a_zip_inside_a_zip_are_read(tmp_path):
    d = tmp_path / "src"
    _export(d / "conversations.json", "c1", "Lead with the price.")
    with zipfile.ZipFile(d / "data-2026-06.zip", "w") as zf:
        zf.writestr("conversations.json", json.dumps([chat("c2", ["Never say 'glazy'."])]))
    inner = tmp_path / "inner.zip"
    with zipfile.ZipFile(inner, "w") as zf:
        zf.writestr("conversations.json", json.dumps([chat("c9", ["Never say 'nifty'."])]))
    with zipfile.ZipFile(tmp_path / "outer.zip", "w") as zf:
        zf.writestr("conversations.json", json.dumps([chat("c1", ["Lead with the price."])]))
        zf.write(inner, "data-2/inner.zip")
    assert set(lines_of(tmp_path, d)[1]) == {"Lead with the price.", "Never say 'glazy'."}
    assert set(lines_of(tmp_path, tmp_path / "outer.zip")[1]) == {"Lead with the price.", "Never say 'nifty'."}


@pytest.mark.parametrize("name", ["conversations (1).json", "conversations-june.json", "Conversations_2.JSON"])
def test_conversation_files_with_any_suffix_are_read(tmp_path, name):
    d = tmp_path / "src"
    _export(d / "conversations.json", "c1", "Lead with the price.")
    _export(d / name, "c3", "Sign off with 'Onwards'.", "2026-07-01T10:00:00Z")
    assert set(lines_of(tmp_path, d)[1]) == {"Lead with the price.", "Sign off with 'Onwards'."}


def test_extensions_are_matched_in_any_case_and_markdown_is_read(tmp_path):
    d = tmp_path / "src"
    d.mkdir()
    (d / "a.md").write_text("User: Use plain words.\nAssistant: Ok.\n", encoding="utf-8")
    (d / "CALL.MD").write_text("User: Never write 'utilise'.\nAssistant: Ok.\n", encoding="utf-8")
    (d / "OLD.TXT").write_text("User: Dates as 3 May.\nAssistant: Ok.\n", encoding="utf-8")
    (d / "b.markdown").write_text("User: Spell out numbers under ten.\nAssistant: Ok.\n", encoding="utf-8")
    got = set(lines_of(tmp_path, d)[1])
    assert got == {"Use plain words.", "Never write 'utilise'.", "Dates as 3 May.", "Spell out numbers under ten."}


def test_a_byte_order_mark_does_not_hide_the_first_message(tmp_path):
    d = tmp_path / "src"
    d.mkdir()
    (d / "bom.md").write_bytes("﻿User: Never use 'leverage'.\nAssistant: Ok.\nUser: Thanks.\nAssistant: Ok.\n".encode())
    (d / "crlf.txt").write_bytes("﻿**User:** Keep it brief.\r\n**Assistant:** Ok.\r\n".encode())
    assert set(lines_of(tmp_path, d)[1]) == {"Never use 'leverage'.", "Thanks.", "Keep it brief."}
    assert "Never use 'leverage'." in lines_of(tmp_path, d / "bom.md")[1]


def test_text_that_is_not_utf8_is_read_as_windows_1252_and_a_warning_says_so(tmp_path, capsys):
    d = tmp_path / "src"
    d.mkdir()
    (d / "cp.txt").write_bytes("User: Write 'café', never 'cafe'.\nAssistant: Ok.\n".encode("cp1252"))
    assert lines_of(tmp_path, d)[1] == ["Write 'café', never 'cafe'."]
    err = capsys.readouterr().err
    assert "cp.txt" in err and "Windows-1252" in err
    convs, warnings = parsers.load_source(d / "cp.txt")
    assert any("Windows-1252" in w for w in warnings) and "�" not in convs[0].turns[0].text


def test_a_claude_code_folder_with_history_sessions_and_depth_is_read_and_the_rest_named(tmp_path):
    claude = tmp_path / ".claude"
    (claude / "projects" / "-home-dev-kiln").mkdir(parents=True)
    (claude / "history.jsonl").write_text(
        json.dumps({"display": "Never say 'synergy'.", "timestamp": 1770000000000, "project": "/home/dev/kiln"}) + "\n"
    )
    ev = {
        "type": "user",
        "uuid": "u1",
        "sessionId": "s",
        "timestamp": "2026-03-01T10:00:00Z",
        "message": {"role": "user", "content": "Write commit messages in the imperative."},
    }
    (claude / "projects" / "-home-dev-kiln" / "s.jsonl").write_text(json.dumps(ev) + "\n")
    export = tmp_path / "export"
    _export(export / "conversations.json", "c1", "Lead with the price.")
    code, got = lines_of(tmp_path, export, extra=["--claude-code-dir", str(claude)])
    assert code == 0 and set(got) == {"Lead with the price.", "Write commit messages in the imperative."}
    convs, warnings = parsers.load_claude_code(claude)
    assert len(convs) == 1 and any("history.jsonl" in w for w in warnings)
    # a .claude folder with a projects folder reads that folder (and names top-level .jsonl files), not every .jsonl in it
    decoy = claude / "plugins" / "decoy.jsonl"
    decoy.parent.mkdir()
    decoy.write_text(json.dumps({**ev, "uuid": "u9", "message": {"role": "user", "content": "Decoy line."}}) + "\n")
    assert [t.text for c in parsers.load_claude_code(claude)[0] for t in c.turns] == [
        "Write commit messages in the imperative."
    ]


def test_sessions_four_levels_down_beside_an_export_are_read(tmp_path):
    d = tmp_path / "src"
    _export(d / "conversations.json", "c1", "Lead with the price.")
    p = d / "backup" / "claude" / "projects" / "-home-dev-kiln" / "s.jsonl"
    p.parent.mkdir(parents=True)
    ev = {
        "type": "user",
        "uuid": "u1",
        "sessionId": "s",
        "timestamp": "2026-03-01T10:00:00Z",
        "message": {"role": "user", "content": "Commit subjects under 50 characters."},
    }
    p.write_text(json.dumps(ev) + "\n")
    code, got = lines_of(tmp_path, d)
    assert code == 0 and set(got) == {"Lead with the price.", "Commit subjects under 50 characters."}


def test_every_file_in_a_folder_is_read_or_named_once_per_folder_and_hidden_files_are_not_mentioned(tmp_path):
    d = tmp_path / "src"
    _export(d / "conversations.json", "c1", "Lead with the price.")
    for n in ("a.png", "b.pdf", "c.docx", "d.csv", "e.xlsx", "f.bin"):
        (d / n).write_bytes(b"x")
    (d / ".hidden").write_text("x")
    (d / "__MACOSX").mkdir()
    (d / "__MACOSX" / "._conversations.json").write_text("x")
    (d / "projects.json").write_text('[{"prompt_template": "Always write in British English."}]')
    convs, warnings = parsers.load_source(d)
    named = [w for w in warnings if "6 file(s)" in w]
    assert len(named) == 1 and str(d) in named[0] and "2 more" in named[0]
    assert any("projects.json" in w and "project instructions" in w for w in warnings)
    assert not any(".hidden" in w or "MACOSX" in w for w in warnings)


def test_unread_files_in_many_folders_are_named_in_a_few_warnings_with_the_rest_counted(tmp_path):
    d = tmp_path / "src"
    _export(d / "conversations.json", "c1", "Lead with the price.")
    for i in range(12):
        (d / f"f{i:02d}").mkdir()
        (d / f"f{i:02d}" / "x.bin").write_bytes(b"x")
    warnings = parsers.load_source(d)[1]
    assert len(warnings) == 8 and "5 more file(s) in 5 other folder(s)" in warnings[-1]


def test_a_folder_with_nothing_readable_says_what_it_found(tmp_path):
    d = tmp_path / "src"
    d.mkdir()
    (d / "a.png").write_bytes(b"x")
    with pytest.raises(Exception, match="nothing recognisable"):
        parsers.load_source(d)


def test_offsets_are_given_a_colon_before_python_reads_them():
    assert parsers.colon_offset("2026-04-01T02:00:00+0530") == "2026-04-01T02:00:00+05:30"
    assert parsers.colon_offset("2026-04-01T02:00:00-07") == "2026-04-01T02:00:00-07:00"
    assert parsers.colon_offset("2026-04-01T02:00:00+05:30") == "2026-04-01T02:00:00+05:30"
    assert parsers.colon_offset("2026-04-01") == "2026-04-01"


def test_an_offset_without_a_colon_is_read_the_same_on_every_python():
    a = parsers.parse_ts("2026-04-01T02:00:00+0530")
    assert a is not None and a.isoformat() == "2026-04-01T02:00:00+05:30"
    assert parsers.parse_ts("2026-04-01T02:00:00+05").utcoffset().total_seconds() == 5 * 3600
    assert parsers.parse_ts("2026-04-01").isoformat().startswith("2026-04-01")


def test_a_chat_without_uuids_in_two_files_is_one_chat_with_one_date(tmp_path):
    d = tmp_path / "src"
    for sub in ("a", "b"):
        (d / sub).mkdir(parents=True)
        (d / sub / "conversations.json").write_text(
            json.dumps([chat(None, ["Use 'we'."], name="Untitled", msg_uuid=False)])
        )
    convs, _ = parsers.load_source(d)
    assert len(longest_copies(convs)) == 1
    res = harvest(convs, Config())
    assert res.conversations == 1 and res.sentences == 1 and res.lines[0].dates == ["2026-03-01"]


# ------------------------------------------------------------------ scopes


def _personal_and_business(n_personal, business_chats):
    out = []
    for i in range(n_personal):
        out.append(chat(f"p{i}", ["Explain compound interest simply."], name=f"Money question {i}"))
    for i in range(business_chats):
        out.append(chat(f"b{i}", ["Write a note for Zendaril Joinery."], name=f"Zendaril Joinery note {i}"))
    return out


def test_one_business_among_thirty_personal_chats_gets_a_scope_and_it_is_written(tmp_path, monkeypatch, capsys):
    d = tmp_path / "src"
    d.mkdir()
    (d / "conversations.json").write_text(json.dumps(_personal_and_business(30, 4)))
    monkeypatch.chdir(tmp_path)
    assert main(["scopes", str(d), "--write"]) == 0
    said = capsys.readouterr().out
    assert "Zendaril" in said and "not needed" not in said and "suggestion" in said and "miss" in said
    assert "[scopes.zendaril]" in (tmp_path / "tonebank.toml").read_text(encoding="utf-8")


def test_a_business_named_in_most_chats_is_listed_too(tmp_path, monkeypatch, capsys):
    d = tmp_path / "src"
    d.mkdir()
    (d / "conversations.json").write_text(json.dumps(_personal_and_business(2, 9)))
    monkeypatch.chdir(tmp_path)
    assert main(["scopes", str(d)]) == 0
    said = capsys.readouterr().out
    assert "Zendaril" in said and "not needed" not in said


def test_scope_counts_count_each_chat_once(tmp_path, monkeypatch, capsys):
    d = tmp_path / "src"
    (d / "x").mkdir(parents=True)
    (d / "y").mkdir()
    chats = _personal_and_business(6, 4)
    for sub in ("x", "y"):
        (d / sub / "conversations.json").write_text(json.dumps(chats))
    monkeypatch.chdir(tmp_path)
    assert main(["scopes", str(d)]) == 0
    assert "in 10 chats" in capsys.readouterr().out


def test_the_harvest_note_lists_scopes_as_a_suggestion(tmp_path, monkeypatch, capsys):
    d = tmp_path / "src"
    d.mkdir()
    (d / "conversations.json").write_text(json.dumps(_personal_and_business(30, 4)))
    monkeypatch.chdir(tmp_path)
    assert main(["harvest", str(d)]) == 0
    said = capsys.readouterr().out
    assert "Zendaril" in said and "not needed" not in said and "can miss a business" in said


# ------------------------------------------------------------------ build


def test_build_never_drops_a_ticked_line_that_differs_only_in_symbols(tmp_path):
    out = tmp_path / "o"
    out.mkdir()
    shutil.copy(FIX / "build_symbols_candidates.md", out / "candidates.md")
    assert main(["build", "--out", str(out), "--no-zip"]) == 0
    text = next(out.rglob("SKILL.md")).read_text(encoding="utf-8")
    ticked = re.findall(r"^- \[x\] (.*?) <!-- id:", (out / "candidates.md").read_text(encoding="utf-8"), re.M)
    assert len(ticked) == 8
    for t in ticked:
        assert t in text, t


def test_exact_duplicates_are_built_once_and_counted(tmp_path, capsys):
    out = tmp_path / "o"
    out.mkdir()
    (out / "candidates.md").write_text(
        "# tonebank candidates\n\n<!-- tonebank:candidates v3 -->\n\n## Scope: everywhere\n\n"
        "- [x] Keep it short. <!-- id:00000001 -->\n- [x] Keep it  short. <!-- id:00000002 -->\n"
        "- [x] Use & not +. <!-- id:00000003 -->\n- [x] Use – not -. <!-- id:00000004 -->\n",
        encoding="utf-8",
    )
    assert main(["build", "--out", str(out), "--no-zip"]) == 0
    err = capsys.readouterr().err
    assert "1 ticked line(s) had the same text" in err
    text = next(out.rglob("SKILL.md")).read_text(encoding="utf-8")
    assert text.count("Keep it short.") == 1 and "Use & not +." in text and "Use – not -." in text


def test_a_dry_run_prints_the_whole_text_it_would_write(tmp_path, capsys):
    out = tmp_path / "o"
    out.mkdir()
    (out / "candidates.md").write_text(
        "# tonebank candidates\n\n<!-- tonebank:candidates v3 -->\n\n## Scope: everywhere\n\n"
        "- [x] Keep it short. <!-- id:00000001 -->\n",
        encoding="utf-8",
    )
    assert main(["build", "--out", str(out), "--dry-run"]) == 0
    said = capsys.readouterr().out
    assert "Would write" in said and "Keep it short." in said and "name: everywhere-style" in said
    assert not list(out.rglob("SKILL.md"))
    assert main(["build", "--out", str(out), "--dry-run", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert any("Keep it short." in t for t in data["contents"].values())


# ------------------------------------------------------------------ texts say what the code does


def test_warnings_are_printed_before_the_summary_that_counts_them(tmp_path, capsys):
    d = tmp_path / "src"
    _export(d / "conversations.json", "c1", "Lead with the price.")
    (d / "a.png").write_bytes(b"x")
    assert main(["harvest", str(d), "--out", str(tmp_path / "o")]) == 0
    cap = capsys.readouterr()
    assert "a.png" in cap.err and "1 warning about files or lines that were not read" in cap.out
    assert "see above" not in cap.out


def test_the_guide_and_agents_md_are_the_same_text_and_carry_the_new_rules():
    guide = (ROOT / "src" / "tonebank" / "guide.md").read_text(encoding="utf-8")
    assert (ROOT / "AGENTS.md").read_text(encoding="utf-8") == guide
    for phrase in (
        "nearest earlier ban or limit in the same chat",
        "`docs`",
        "`commit message`",
        "`changelog`",
        "plural noun that names a kind of output",
        "names no kind of writing is general, even when it comes from a chat about one kind of writing",
        "Drop a leading list number",
        "leave unticked lines exactly as they are",
        "Remove personal details",
        "read the built `SKILL.md` again",
        "ordered by file path",
        "Check the scopes with the person",
    ):
        assert phrase in guide, phrase
    assert "in the order it was read" not in guide


def test_stale_texts_are_gone():
    root = ROOT / "src" / "tonebank"
    assert "de-duplicated by uuid" not in (root / "parsers.py").read_text(encoding="utf-8")
    assert "follows an assistant message" not in (root / "harvest.py").read_text(encoding="utf-8")
    assert "tick the lines that were said in two or more chats" not in (root / "cli.py").read_text(encoding="utf-8")


def test_no_real_platform_names_in_the_examples_or_the_guide():
    for path in (
        ROOT / "examples" / "make_example.py",
        ROOT / "examples" / "claude-export" / "conversations.json",
        ROOT / "AGENTS.md",
        ROOT / "README.md",
    ):
        text = path.read_text(encoding="utf-8").lower()
        assert "face" + "book" not in text and "insta" + "gram" not in text, path


def test_parse_config_import_is_used():  # keeps the import list honest for the helpers above
    assert parse_config({"scopes": {}}).scopes == {}
