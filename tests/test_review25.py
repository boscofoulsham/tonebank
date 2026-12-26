"""Fixes after the round 25 review: a listed name with and without its middle names, a name that runs into an address,
a net that leaves code, spreadsheets, headlines and part numbers alone, Claude Code storage inside zips, stray bytes in
UTF-8 files, pipes, and `writing:` values. Invented data only."""

import io
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from tonebank import parsers
from tonebank.cli import main
from tonebank.config import Config, load_config
from tonebank.harvest import harvest
from tonebank.redact import compile_names, redact

sys.path.insert(0, str(Path(__file__).parent))
import keepers25  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIX = Path(__file__).parent / "fixtures" / "review25"
README = (ROOT / "README.md").read_text(encoding="utf-8")
STAMP = "2026-05-01T10:00:00Z"


def chat(uid, text, name="Quarry note"):
    msgs = [{"uuid": f"{uid}-h", "sender": "human", "text": text, "created_at": STAMP}]
    return {"uuid": uid, "name": name, "created_at": STAMP, "chat_messages": msgs}


def session(text):
    ev = {"type": "user", "uuid": text[:8], "timestamp": STAMP, "message": {"role": "user", "content": text}}
    return json.dumps(ev) + "\n"


def zipped(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return buf.getvalue()


def listed(tmp_path, src, *args):
    code = main(["harvest", str(src), "--out", str(tmp_path / "out"), "--force", *map(str, args)])
    md = tmp_path / "out" / "candidates.md"
    return code, re.findall(r"^- \[ \] (.*?) <!--", md.read_text(encoding="utf-8"), re.M) if md.exists() else []


# ------------------------------------------------------------------ H1: middle names and initials

LISTED = ["Wendeline J. Quabbenhurst", "Wendeline Quabbenhurst", "Wendeline Jane Quabbenhurst"]
TYPED = [
    "Wendeline J. Quabbenhurst",
    "Wendeline J Quabbenhurst",
    "Wendeline j. Quabbenhurst",
    "Wendeline Quabbenhurst",
    "Wendeline\nQuabbenhurst",
    "Wendeline\r\nQuabbenhurst",
    "Wendeline J.\nQuabbenhurst",
    "Wendeline\nJ. Quabbenhurst",
    "Wendeline\nJ.\nQuabbenhurst",
    "Wendeline J.Quabbenhurst",
    "Wendeline J. K. Quabbenhurst",
    "Wendeline Jane Quabbenhurst",
    "Wendeline Jane\nQuabbenhurst",
    "Wendeline\nJane Quabbenhurst",
    "Wendeline Jane Mary Quabbenhurst",
    "Wendeline Anne-Marie Quabbenhurst",
    "Wendeline Élise Quabbenhurst",
    "wendeline jane quabbenhurst",
    "WENDELINE J QUABBENHURST",
    "WENDELINE JANE QUABBENHURST",
    "wendeline_j_quabbenhurst",
    "wendeline-jane-quabbenhurst",
    "wendeline.j.quabbenhurst",
    "WendelineJQuabbenhurst",
    "WendelineJaneQuabbenhurst",
]


@pytest.mark.parametrize("name", LISTED)
@pytest.mark.parametrize("typed", TYPED)
def test_a_name_is_replaced_with_and_without_its_middle_name_whichever_is_listed(name, typed):
    assert redact(f"Thank {typed} today", [name]) == "Thank [name] today"


def test_every_name_form_the_readme_gives_as_an_example_is_replaced():
    block = re.search(r"<!-- name forms -->(.*?)<!-- /name forms -->", README, re.S).group(1)
    rows = re.findall(r"^\s+- listed `([^`]+)`: (.+)$", block, re.M)
    assert len(rows) >= 6
    count = 0
    for name, forms in rows:
        for form in re.findall(r"`([^`]+)`", forms):
            text = form.replace("\\n", "\n").replace("\\u0301", "\u0301")
            out = redact(f"See {text} today", [name])
            left = [w for w in re.split(r"[\W_]+", name) if len(w) > 2 and w.lower() in out.lower()]
            assert not left and "[name]" in out, (name, form, out)
            count += 1
    assert count >= 25
    apart = re.search(r"<!-- kept apart -->(.*?)<!-- /kept apart -->", README, re.S).group(1)
    pairs = re.findall(r"`([^`]+)` for listed `([^`]+)`", apart)
    assert len(pairs) >= 4
    for text, name in pairs:
        assert redact(text.replace("\\n", "\n"), [name]) == text.replace("\\n", "\n"), text


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("Anna and Smith", "Anna Smith"),
        ("ANNA AND SMITH", "Anna Smith"),
        ("Anna called Smith", "Anna Smith"),
        ("Anna's Smith machine", "Anna Smith"),
        ("Ask Anna. Then Smith", "Anna Smith"),
        ("Anna, Bob Smith", "Anna Smith"),
        ("Anna - Bob - Smith", "Anna Smith"),
        ("Anna\nBob\nSmith", "Anna Smith"),
        ("Anna/Bob/Smith", "Anna Smith"),
        ("Anna Bob Cat Dot Smith", "Anna Smith"),
        ("Anna Blake", "Anna Lake"),
        ("Anna BLake", "Anna Lake"),
        ("The Red Bakery", "The Old Bakery"),
        ("The Bakery", "The Old Bakery"),
    ],
)
def test_ordinary_words_between_two_parts_of_a_name_keep_them_apart(text, name):
    assert redact(text, [name]) == text


def test_a_name_across_a_line_break_is_replaced_in_lines_and_titles():
    for name in LISTED:
        for i, typed in enumerate(TYPED):
            convs = parsers.parse_claude_ai_data([chat(f"h{i}", f"Thank {typed} now", name=f"Note for {typed}")])[0]
            (line,) = harvest(convs, Config(redact_names=[name])).lines
            assert (line.text, line.chats) == ("Thank [name] now", ["Note for [name]"])


def test_a_rejected_middle_does_not_hide_a_later_name():
    assert redact("Anna and Smith met Anna B. Smith", ["Anna Smith"]) == "Anna and Smith met [name]"
    assert redact("Anna - Anna B. Smith", ["Anna Smith"]) == "Anna - [name]"
    assert redact("Anna Smith and Anna Jo Smith", ["Anna Smith", "Anna"]) == "[name] and [name]"


@pytest.mark.parametrize("name", ["Ǿsvin Brask", "Ǽrin Vole"])
def test_letters_with_an_accent_on_a_joined_letter_match_both_ways(name):
    import unicodedata

    for a in (name, unicodedata.normalize("NFD", name)):
        for b in (name, unicodedata.normalize("NFD", name)):
            assert redact(f"Thank {a} now", [b]) == "Thank [name] now"


@pytest.mark.parametrize("sep", "\u2e3a\u2e3b\u301c\u2053\u058a\u30a0\u02bb\u2032\u2027\u2219\u30fb\u201b")
def test_the_other_dashes_dots_and_apostrophes_separate_the_parts_of_a_name(sep):
    assert redact(f"Thank Ysolde{sep}Marrowkin now", ["Ysolde Marrowkin"]) == "Thank [name] now"
    assert redact("Thank Ysol\ufe0fde Marrowkin now", ["Ysolde Marrowkin"]) == "Thank [name] now"


# ------------------------------------------------------------------ H2: a name that runs into an address


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("Send it to Ysolde Marrowkin@example.com today", "Send it to [name] [email] today"),
        ("Copy Perrin J. Calloweth@example.org in", "Copy [name] [email] in"),
        ("Copy Perrin Calloweth@example.org in", "Copy [name] [email] in"),
        ("Write to Ysolde Marrowkin|ysolde@example.com now", "Write to [name] [email] now"),
        ("Write to Ysolde Marrowkin/ysolde@example.com now", "Write to [name] [email] now"),
        ("Write to Ysolde Marrowkin <ysolde@example.com> now", "Write to [name] <[email]> now"),
        ("Write to ysolde.marrowkin@example.com now", "Write to [email] now"),
        ("Write to post@ysoldemarrowkin.example.com now", "Write to [email] now"),
        ("See ysolde marrowkin.com for her prices", "See [name] [url] for her prices"),
        ("See Ysolde Marrowkin.net/menu for it", "See [name] [url] for it"),
        ("See ysolde-marrowkin.org for it", "See [url] for it"),
        ("See https://example.com/ysolde_marrowkin/x for it", "See [url] for it"),
        ("See www.ysoldemarrowkin.example.com for it", "See [url] for it"),
        ("Open Ysolde Marrowkin.pdf now", "Open [name].pdf now"),
    ],
)
def test_no_part_of_a_name_is_left_beside_an_address(text, want):
    assert redact(text, ["Ysolde Marrowkin", "Perrin J. Calloweth"]) == want
    convs = parsers.parse_claude_ai_data([chat("h2", text, name=text)])[0]
    got = harvest(convs, Config(redact_names=["Ysolde Marrowkin", "Perrin J. Calloweth"])).lines[0]
    assert (got.text, got.chats[0]) == (want, want)


def test_the_marks_used_while_redacting_cannot_be_typed():
    assert redact("a\ufdd0b \ufdd1 Wrenna", ["Wrenna"]) == "ab  [name]"


# ------------------------------------------------------------------ M1: ordinary text stays


def test_the_keepers_of_round_25_are_unchanged_and_the_readme_gives_the_counts():
    rows = json.loads((FIX / "R-rows.json").read_text(encoding="utf-8"))
    keep = [r["message"] for r in rows if r["kind"] == "keep"]
    assert len(keep) == 75 and set(keepers25.REVIEWER) <= set(keep) and len(keepers25.SIBLINGS) == 55
    changed = [t for t in keep + keepers25.SIBLINGS if redact(t) != t]
    assert changed == []
    assert "0 of the 75" in README and "0 of the 55" in README


def _rates():
    """How many of the reviewer's 492 variants leak in the listed line, by kind and class."""
    rows = [r for r in json.loads((FIX / "R-rows.json").read_text(encoding="utf-8")) if r["kind"] != "keep"]
    names = compile_names(load_config(FIX / "R.toml").redact_names)
    mark = {"street": "address"}
    out = {}
    for r in rows:
        shown = redact(r["message"], names)
        n, bad = out.get((r["kind"], r["cls"]), (0, 0))
        out[(r["kind"], r["cls"])] = (n + 1, bad + (f"[{mark.get(r['kind'], r['kind'])}]" not in shown))
    return out


def test_the_rates_on_the_reviewers_variants_are_the_ones_in_the_readme():
    rates = _rates()
    assert rates[("name", "stated")] == (290, 0)
    best = {k: v for (k, cls), v in rates.items() if cls == "stated" and k != "name"}
    assert best == {
        "email": (25, 0),
        "phone": (30, 1),
        "amount": (28, 1),
        "postcode": (20, 1),
        "street": (24, 18),
        "url": (20, 2),
    }
    assert "0 of 290" in README and "23 of 147" in README and "18 of 24" in README


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("Visit example.org or book at example.net/x.", "Visit [url] or book at [url]"),
        ("Our website is shop.example.org today", "Our website is [url] today"),
        ("See example.com, please", "See [url], please"),
        ("It costs $12 or $10-$20 now", "It costs [amount] or $10-$20 now"),
        ("The price is $40.", "The price is [amount]."),
        ("Only $100 left, US$40 off", "Only [amount] left, US$40 off"),
        ("Say US$450 there", "Say US[amount] there"),
        ("Between £20 - £30 or £5–10", "Between [amount] or [amount]"),
        ("Pay £20 - 10 cards", "Pay [amount] - 10 cards"),
        ("Postcode: ZZ11ZZ.", "Postcode: [postcode]."),
        ("We are at 14 Example Street, Exampleton, ZZ1 1ZZ.", "We are at [address], Exampleton, [postcode]."),
        ("14 Example Road\nExampleton\nZZ1 1ZZ", "[address]\nExampleton\n[postcode]"),
        ("Our address is 9 Example Lane", "Our address is [address]"),
        ("Deliver to 9 Example Lane by noon", "Deliver to [address] by noon"),
        ("Call us on 202-555-0143 or (202) 555-0143", "Call us on [phone] or [phone]"),
        ("Ring 0 7700 900123 now", "Ring [phone] now"),
        ("Dial +353 1 555 0110 now", "Dial [phone] now"),
        ("Dial 0044 7700 900123 now", "Dial [phone] now"),
    ],
)
def test_a_clear_signal_is_still_enough(text, want):
    assert redact(text) == want


@pytest.mark.parametrize(
    "text",
    [
        "We are at 14 Example Street bikes",
        "We are at 14 Example Road Trips",
        "We are at 14 The Example Road",
        "Change the title to 14 Example Road",
        "Deliver to 14 Example Road-side stalls",
        "Floor 14 Example Road, ZZ1 1XX",
        "Ring 09 10 11 12 13 14",
        "Use app.com and self.com",
        "Use shop.com_port and shop.com.port and shop.com() and $shop.com",
    ],
)
def test_a_street_or_number_shape_in_another_sense_stays(text):
    assert redact(text).replace("[postcode]", "ZZ1 1XX") == text


def test_a_hyphenated_number_with_a_valid_isbn_10_check_digit_is_a_book():
    """No `ISBN` before it, so only the check digit tells it from a telephone number."""
    assert redact("Cite 0-7700-9004-4 in the notes") == "Cite 0-7700-9004-4 in the notes"
    assert redact("Cite 0-7700-9004-5 in the notes") == "Cite [phone] in the notes"
    assert redact("ISBN 0-7700-9004-5 has a wrong digit") == "ISBN 0-7700-9004-5 has a wrong digit"


# ------------------------------------------------------------------ M2 and L4: Claude Code storage, in zips and folders

NOBODY = "User: Nobody typed this.\nAssistant: ok\n"


def _backup(prefix):
    return {
        f"{prefix}-home-dev-site/abc.jsonl": session("Keep commit subjects short."),
        f"{prefix}-home-dev-site/abc/tool-results/out.txt": NOBODY,
        f"{prefix}-home-dev-site/abc/notes.md": NOBODY,
        f"{prefix}-home-dev-site/abc/subagents/agent-1.jsonl": session("Nobody typed this."),
        f"{prefix}-home-dev-site/memory/MEMORY.md": NOBODY,
    }


@pytest.mark.parametrize("prefix", ["projects/", "claude-backup/projects/", ""])
@pytest.mark.parametrize("nested", [False, True])
def test_a_zipped_projects_folder_is_read_for_sessions_only(tmp_path, capsys, prefix, nested):
    src = tmp_path / "src"
    src.mkdir()
    data = zipped(_backup(prefix))
    (src / "backup.zip").write_bytes(zipped({"inner.zip": data}) if nested else data)
    code, lines = listed(tmp_path, src)
    err = capsys.readouterr().err
    assert code == 0 and lines == ["Keep commit subjects short."]
    assert "3 file(s) inside the zip are beside Claude Code sessions" in err and "tool-results/out.txt" in err
    assert "1 file(s) inside the zip are logs of agents" in err and "subagents/agent-1.jsonl" in err


def test_a_zip_with_only_side_files_names_them(tmp_path):
    z = tmp_path / "b.zip"
    z.write_bytes(zipped({"abc/tool-results/out.txt": NOBODY}))
    convs, warnings = parsers.load_zip(z)
    assert convs == [] and any("out.txt" in w for w in warnings)


def test_a_transcript_beside_sessions_in_an_ordinary_zip_folder_is_read(tmp_path):
    z = tmp_path / "b.zip"
    z.write_bytes(zipped({"notes/abc.jsonl": session("Open with the date."), "notes/call.md": "User: Be brief.\n"}))
    assert sorted(c.turns[0].text for c in parsers.load_zip(z)[0]) == ["Be brief.", "Open with the date."]


@pytest.mark.parametrize("root", ["src", "src/projects"])
def test_an_ordinary_folder_called_projects_is_read_like_any_other(tmp_path, capsys, root):
    d = tmp_path / "src" / "projects" / "client-work"
    d.mkdir(parents=True)
    (d / "export.zip").write_bytes(zipped({"conversations.json": json.dumps([chat("p1", "Never write 'leverage'.")])}))
    (d / "conversations.json").write_text(json.dumps([chat("p2", "Use short paragraphs.")]), encoding="utf-8")
    (d / "call.md").write_text("User: Say 'we'.\nAssistant: ok\n", encoding="utf-8")
    code, lines = listed(tmp_path, tmp_path / root)
    assert code == 0 and set(lines) == {"Never write 'leverage'.", "Use short paragraphs.", "Say 'we'."}
    assert "Claude Code" not in capsys.readouterr().err


def test_an_export_inside_a_real_projects_folder_is_read_and_notes_are_not(tmp_path, capsys):
    d = tmp_path / "projects"
    for name, data in _backup("").items():
        (d / name).parent.mkdir(parents=True, exist_ok=True)
        (d / name).write_text(data, encoding="utf-8")
    (d / "conversations.json").write_text(json.dumps([chat("p3", "Use short paragraphs.")]), encoding="utf-8")
    code, lines = listed(tmp_path, d)
    assert code == 0 and set(lines) == {"Keep commit subjects short.", "Use short paragraphs."}
    assert "MEMORY.md" in capsys.readouterr().err


def test_dot_claude_projects_is_storage_even_without_a_session(tmp_path, capsys):
    d = tmp_path / ".claude" / "projects" / "site"
    d.mkdir(parents=True)
    (d / "notes.md").write_text(NOBODY, encoding="utf-8")
    assert main(["harvest", str(tmp_path / ".claude" / "projects"), "--out", str(tmp_path / "o")]) == 2
    assert "not session files" in capsys.readouterr().err


# ------------------------------------------------------------------ M3: stray bytes

NAME = "Ľudmila Vřesňáková"


@pytest.mark.parametrize(
    ("stray", "read_as"), [(b"\x80", "€"), (b"\x92", "’"), (b"\xe9", "é"), (b"\x81", "\x81"), (b"\xe2\x82", "â‚")]
)
def test_one_stray_byte_changes_only_itself(tmp_path, capsys, stray, read_as):
    head = f"User: Thank {NAME} for the café photos — they’re lovely.\nAssistant: ok\nUser: Price "
    f = tmp_path / "call.md"
    f.write_bytes(head.encode() + stray + " each, naïve.\n".encode())
    text, warnings = parsers.decode_text(f.read_bytes(), "call.md")
    assert text == head + read_as + " each, naïve.\n"
    assert len(warnings) == 1 and f"{len(stray)} byte(s) that are not UTF-8" in warnings[0]
    code, lines = listed(tmp_path, f, "--redact-name", NAME)
    assert code == 0 and lines[0] == "Thank [name] for the café photos — they’re lovely."
    assert "Windows-1252" in capsys.readouterr().err


def test_a_name_on_the_same_line_as_many_stray_bytes_is_still_found():
    raw = f"Thank {NAME} ".encode() + b"\x93now\x94 \x96 \x85 \x80 \x92 \x91 \xa3 \xe9 \xe8 \xfc \xf6"
    text, _ = parsers.decode_text(raw, "x")
    assert redact(text, [NAME]).startswith("Thank [name] “now” – … € ’ ‘ £ é è ü ö")


def test_other_alphabets_and_marks_keep_their_text():
    for good in ("Пишите коротко", "Γράψτε σύντομα", "短く書いて", "\ufeffPlain"):
        text, warnings = parsers.decode_text(good.encode() + b" \x80", "x")
        assert text == good.lstrip("\ufeff") + " €" and warnings


def test_a_windows_1252_file_is_still_read_whole():
    for text in ("Café “quoted” – naïve", "«CAFÉ» É» ß» “Spaß“ – ok"):
        assert parsers.decode_text(text.encode("cp1252"), "x")[0] == text
    assert "Latin-1" in parsers.decode_text(b"caf\xe9 \x81", "x")[1][0]


def test_a_stray_byte_in_a_session_keeps_the_other_lines(tmp_path):
    f = tmp_path / "s.jsonl"
    ev = {"type": "user", "timestamp": STAMP, "message": {"role": "user", "content": f"Thank {NAME}."}}
    line = json.dumps(ev, ensure_ascii=False).encode()
    f.write_bytes(line + b"\n" + line.replace(NAME.encode(), b"\x80 5") + b"\n")
    code, lines = listed(tmp_path, f, "--redact-name", NAME)
    assert code == 0 and lines[0] == "Thank [name]." and len(lines) == 2


# ------------------------------------------------------------------ L5, L6: writing values and pipes


def _ticked(tmp_path, writing):
    src = tmp_path / "conversations.json"
    src.write_text(json.dumps([chat("w1", "Open with the date.", name="Pindle note")]), encoding="utf-8")
    cfg = tmp_path / "t.toml"
    cfg.write_text('redact_names = ["Ysolde Marrowkin"]\n[scopes.pindle]\nkeywords = ["Pindle"]\n', encoding="utf-8")
    out = tmp_path / "o"
    assert main(["harvest", str(src), "--config", str(cfg), "--out", str(out)]) == 0
    md = out / "candidates.md"
    text = re.sub(r"- \[ \] (.*)", rf"- [x] \1\n  - writing: {writing}", md.read_text(encoding="utf-8"), count=1)
    md.write_text(text, encoding="utf-8")
    return ["build", "--config", str(cfg), "--out", str(out)], out


@pytest.mark.parametrize("extra", [[], ["--dry-run"], ["--split-by-task"]])
def test_a_listed_name_in_a_writing_value_is_refused_without_printing_it(tmp_path, capsys, extra):
    args, out = _ticked(tmp_path, "ysolde marrowkin letters")
    capsys.readouterr()
    assert main([*args, *extra]) == 2
    seen = capsys.readouterr()
    assert "`writing:` line" in seen.err and "marrowkin" not in (seen.out + seen.err).lower()
    assert not (out / "skills").exists()


@pytest.mark.parametrize("extra", [[], ["--split-by-task"]])
def test_angle_brackets_in_a_writing_value_build_a_valid_skill(tmp_path, extra):
    args, out = _ticked(tmp_path, "emails <100 words>")
    assert main([*args, *extra]) == 0
    (skill,) = (out / "skills").rglob("SKILL.md")
    text = skill.read_text(encoding="utf-8")
    assert "mails 100 words" in text and "<100" not in text and "words>" not in text


def test_a_writing_value_of_brackets_only_is_general(tmp_path):
    args, out = _ticked(tmp_path, "<>")
    assert main(args) == 0
    assert "## Rules" in next((out / "skills").rglob("SKILL.md")).read_text(encoding="utf-8")


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="named pipes are a Unix thing")
def test_a_named_pipe_is_skipped_with_a_warning_and_refused_as_a_source(tmp_path):
    src = tmp_path / "src"
    (src / "projects").mkdir(parents=True)
    (src / "real.md").write_text("User: Use short words.\nAssistant: ok\n", encoding="utf-8")
    (src / "projects" / "s.jsonl").write_text(session("Open with the date."), encoding="utf-8")
    for name in ("pipe.md", "pipe.jsonl", "conversations.json", "x.zip"):
        os.mkfifo(src / name)

    def cli(*args):  # in a process of its own: a regression would hang, not fail
        return subprocess.run(
            [sys.executable, "-m", "tonebank", "harvest", *map(str, args), "--out", str(tmp_path / "o"), "--force"],
            capture_output=True,
            text=True,
            timeout=30,
            env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        )

    r = cli(src)
    assert r.returncode == 0 and r.stderr.count("not a regular file") == 4
    assert cli("--claude-code-dir", src).returncode == 0
    r = cli(src / "pipe.md")
    assert r.returncode == 2 and "not a regular file" in r.stderr


# ------------------------------------------------------------------ the review 25 data sets


def _load(name):
    if name == "M":
        convs = parsers.load_source(FIX / "M" / "dl")[0] + parsers.load_claude_code(FIX / "M" / "claude-home")[0]
    else:
        convs = parsers.load_source(FIX / "K" / "export.zip")[0] + parsers.load_source(FIX / "K" / "transcripts")[0]
        convs += parsers.load_claude_code(FIX / "K" / "claude-code")[0]
    return harvest(convs, load_config(FIX / name / f"{name}.toml")).lines


def test_every_occurrence_of_the_review_25_sets_is_listed_exactly_with_its_date_and_nothing_else():
    truth = json.loads((FIX / "truth.json").read_text(encoding="utf-8"))
    assert len(truth) == 407
    for name in "MK":
        want, got = {}, {}
        for t in truth:
            if t["set"] == name:
                want.setdefault((t["scope"], t["expected"]), []).append(t["date"] or "")
        for ln in _load(name):
            got[(ln.scope, ln.text)] = ln.dates
        assert {k: sorted(v) for k, v in got.items()} == {k: sorted(v) for k, v in want.items()}
