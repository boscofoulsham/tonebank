"""Fixes after the round 24 review: a listed name is matched wherever it is not next to a letter (file names, handles,
folders, camel case), scopes never take a listed name, every folder is followed or named, the best-effort net puts
precision first, a bad zip member is a warning, a Claude Code projects folder is read only for sessions, and the guide
agrees with itself. Invented data only."""

import json
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path

import pytest

from tonebank import parsers
from tonebank.build import guard_listed_names
from tonebank.candidates import Item
from tonebank.cli import main
from tonebank.config import Config, load_config, parse_config
from tonebank.errors import UserError
from tonebank.harvest import harvest
from tonebank.redact import compile_name_parts, compile_names, redact
from tonebank.scopes import ScopeSuggestion, drop_listed, suggest_scopes

sys.path.insert(0, str(Path(__file__).parent))
import keepers24  # noqa: E402
import review24_variants as V  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIX = Path(__file__).parent / "fixtures" / "review24"
NAME = "Quorrina Velsthwaite"


def chat(uid, texts, name="Quarry note", start="2026-03-01T10:00:00Z"):
    msgs = []
    for i, t in enumerate(texts):
        msgs += [
            {"uuid": f"{uid}-h{i}", "sender": "human", "text": t, "created_at": start},
            {"uuid": f"{uid}-a{i}", "sender": "assistant", "text": "Ok.", "created_at": start},
        ]
    return {"uuid": uid, "name": name, "created_at": start, "chat_messages": msgs}


def run(tmp_path, *args, capsys=None):
    code = main(["harvest", *map(str, args), "--out", str(tmp_path / "out"), "--force"])
    md = tmp_path / "out" / "candidates.md"
    text = md.read_text(encoding="utf-8") if md.exists() else ""
    return code, text, (capsys.readouterr() if capsys else None)


# ------------------------------------------------------------------ H1: listed names next to digits, underscores, slashes


@pytest.mark.parametrize(
    "text",
    [
        "Send invoice_quorrina_velsthwaite.pdf today.",
        "Send quorrina_velsthwaite_2026.docx today.",
        "Send @QuorrinaVelsthwaite2 today.",
        "Send QuorrinaVelsthwaite1990 today.",
        "Send IMG_quorrina_velsthwaite today.",
        "Send photo_QuorrinaVelsthwaite today.",
        "Open /home/dev/quorrina-velsthwaite-site/index.html now.",
        "Open C:\\Users\\quorrina.velsthwaite\\notes.txt now.",
        "Mail quorrina.velsthwaite@example.com now.",
        "Tag #QuorrinaVelsthwaite2026 now.",
        "Use QUORRINA_VELSTHWAITE_V2 now.",
        "Use quorrina/velsthwaite/2026 now.",
        "Use 7quorrina+velsthwaite9 now.",
        "Ask sendQuorrinaVelsthwaite today.",
        "Ask QuorrinaVelsthwaiteInvoice today.",
        "Ask xQuorrinaVelsthwaiteY today.",
        "Ask [Quorrina Velsthwaite] and (quorrina_velsthwaite) today.",
        "Ask quorrina-velsthwaite's team today.",
        "Ask Quorrina\u00a0Velsthwaite\u00a0Ltd today.",
        "Ask QuorrinaVelsthwaite_QuorrinaVelsthwaite2 today.",
    ],
)
def test_a_listed_name_next_to_a_digit_underscore_slash_or_dot_is_replaced(text):
    out = redact(text, [NAME])
    assert "orrina" not in out.lower() and "elsthwaite" not in out.lower(), out


def test_the_reviewers_48_glued_forms_and_all_335_stated_forms_do_not_leak():
    pat = compile_names(V.NAMES)
    bad = []
    for _cat, kind, text, secrets, _t in V.V:
        if kind not in ("name-glued", "name-stated"):
            continue
        out = V.fold(redact(text, pat))
        bad += [(text, s) for s in secrets if s in out]
    assert bad == []
    assert sum(1 for v in V.V if v[1] == "name-glued") == 48


def test_letters_next_to_a_name_without_a_change_of_case_keep_a_different_word_apart():
    assert redact("Annabelle and Annalise and Joanna", ["Anna"]) == "Annabelle and Annalise and Joanna"
    assert redact("Anna's and Anna2 and anna_ and Anna.", ["Anna"]) == "[name]'s and [name]2 and [name]_ and [name]."
    assert redact("AnnaBelle", ["Anna"]) == "[name]Belle"  # a capital after a lower-case letter is a word edge
    assert redact("Banna", ["Anna"]) == "Banna"
    assert redact("BAnna", ["Anna"]) == "BAnna"  # capital then capital: no edge
    assert redact("bAnna", ["Anna"]) == "b[name]"


def test_camel_case_inside_a_listed_name_still_matches():
    assert redact("lÉontine and LeoNtine", ["Léontine"]) == "[name] and [name]"
    assert redact("McDonald", ["Mc Donald"]) == "[name]"


def test_titles_and_project_folder_titles_hide_a_glued_listed_name(tmp_path, capsys):
    cfg = tmp_path / "tonebank.toml"
    cfg.write_text(f'redact_names = ["{NAME}"]\n', encoding="utf-8")
    proj = tmp_path / "projects" / "p"
    proj.mkdir(parents=True)
    for i, folder in enumerate(
        [
            "/home/dev/quorrina_velsthwaite_site",
            "/home/dev/QuorrinaVelsthwaite2026",
            "/home/dev/quorrina-velsthwaite-site",
        ]
    ):
        ev = {
            "type": "user",
            "uuid": f"u{i}",
            "timestamp": "2026-03-01T10:00:00Z",
            "cwd": folder,
            "message": {"role": "user", "content": "Keep commit subjects short."},
        }
        (proj / f"s{i}.jsonl").write_text(json.dumps(ev) + "\n", encoding="utf-8")
    export = tmp_path / "src"
    export.mkdir()
    (export / "conversations.json").write_text(
        json.dumps([chat("t1", ["Open with the date."], name="Invoice_quorrina_velsthwaite_2026 notes")]),
        encoding="utf-8",
    )
    code = main(
        [
            "harvest",
            str(export),
            "--claude-code-dir",
            str(tmp_path / "projects"),
            "--config",
            str(cfg),
            "--out",
            str(tmp_path / "o"),
        ]
    )
    text = (tmp_path / "o" / "candidates.md").read_text(encoding="utf-8")
    seen = capsys.readouterr()
    assert code == 0
    for s in (text, seen.out, seen.err):
        assert "orrina" not in s.lower() and "elsthwaite" not in s.lower()


def test_a_file_name_with_a_listed_name_is_hidden_in_the_warning(tmp_path, capsys):
    cfg = tmp_path / "tonebank.toml"
    cfg.write_text(f'redact_names = ["{NAME}"]\n', encoding="utf-8")
    src = tmp_path / "src"
    src.mkdir()
    (src / "conversations.json").write_text(json.dumps([chat("n2", ["Open with the date."])]), encoding="utf-8")
    (src / "quorrina_velsthwaite_notes.docx").write_bytes(b"PK")
    (src / "Quorrina Velsthwaite invoice.pdf").write_bytes(b"%PDF")
    main(["harvest", str(src), "--config", str(cfg), "--out", str(tmp_path / "o")])
    err = capsys.readouterr().err
    assert "[name]_notes.docx" in err and "orrina" not in err.lower()


def test_the_reviewers_variants_names_and_keepers_through_harvest(tmp_path):
    """The 721 variants of review 24 through `harvest` (lines and titles): names never leak, keepers never change; the
    best-effort leaks are counted and the README quotes the count."""
    stats = _probe24(tmp_path)
    assert stats["name-stated"] == (335, 0) and stats["name-glued"] == (48, 0)
    assert stats["keep"] == (45, 0)
    assert stats["best-stated"] == (224, 13)
    assert stats["name-unstated"] == (59, 25) and stats["best-unstated"] == (10, 9)


def _probe24(tmp_path):
    convs = []
    for i, (_cat, _kind, text, _sec, title) in enumerate(V.V):
        raw = chat(f"r24-{i:05d}", [text], name=f"P{i:04d} {text}" if title else f"P{i:04d}")
        convs += parsers.parse_claude_ai_data([raw])[0]
    res = harvest(convs, Config(redact_names=V.NAMES))
    by, titles = {}, {}
    for ln in res.lines:
        for c in ln.chats:
            m = re.match(r"^(P\d{4})", c)
            if m:
                by.setdefault(m.group(1), []).append(ln.text)
                titles[m.group(1)] = c
    stats = {}
    for i, (_cat, kind, text, sec, title) in enumerate(V.V):
        tag = f"P{i:04d}"
        outs = by.get(tag, []) + ([titles.get(tag, "")[6:]] if title else [])
        n, bad = stats.get(kind, (0, 0))
        if kind == "keep":
            want = " ".join(text.split())
            bad += 0 if by.get(tag) == [want] and titles.get(tag, "")[6:] == want else 1
        else:
            bad += 1 if any(s in V.fold(o) for o in outs for s in sec) else 0
        stats[kind] = (n + 1, bad)
    return stats


# ------------------------------------------------------------------ H2: scopes never take a listed name


def _n3_export(tmp_path):
    chats = []
    for i, (title, lines) in enumerate(
        [
            (
                "Quorrina Velsthwaite launch email",
                ["Write the Quorrina Velsthwaite launch email.", "Never say 'exclusive'."],
            ),
            ("Quorrina Velsthwaite price list", ["Update the Quorrina Velsthwaite price list.", "Use sentence case."]),
            ("Quorrina Velsthwaite spring post", ["Post about the Quorrina Velsthwaite spring range.", "No hashtags."]),
            ("Quorrina Velsthwaite thank-you card", ["Write a thank-you card for Quorrina Velsthwaite customers."]),
            ("Weekend walk", ["Find a flat walk."]),
            ("Birthday card", ["Make it funny."]),
            ("Fix my CV", ["One page."]),
        ]
    ):
        chats.append(chat(f"n3-{i}", lines, name=title, start=f"2026-0{1 + i}-0{1 + i}T10:00:00Z"))
    src = tmp_path / "src"
    src.mkdir()
    (src / "conversations.json").write_text(json.dumps(chats), encoding="utf-8")
    return src


@pytest.mark.parametrize("listed", [["Quorrina Velsthwaite"], ["Quorrina", "Velsthwaite"], ["Quorrina"]])
def test_scopes_never_suggests_or_writes_a_listed_name(tmp_path, capsys, listed):
    src = _n3_export(tmp_path)
    cfg = tmp_path / "tonebank.toml"
    cfg.write_text("redact_names = " + json.dumps(listed) + "\n", encoding="utf-8")
    # without the list, the name is suggested as a business: that is what makes this a test
    assert any("orrina" in k for sg in suggest_scopes(parsers.load_source(src)[0], None) for k in sg.keywords)
    assert main(["scopes", str(src), "--config", str(cfg), "--write"]) == 0
    out = capsys.readouterr()
    assert "orrina" not in (out.out + out.err).lower() and "elsthwaite" not in (out.out + out.err).lower()
    assert "[scopes" not in cfg.read_text(encoding="utf-8")
    assert "were left out" in out.out and "not shown" in out.out
    assert main(["harvest", str(src), "--config", str(cfg), "--out", str(tmp_path / "o")]) == 0
    seen = capsys.readouterr()
    md = (tmp_path / "o" / "candidates.md").read_text(encoding="utf-8")
    assert "orrina" not in (md + seen.out + seen.err).lower()
    assert "## Scope: everywhere" in md
    md_path = tmp_path / "o" / "candidates.md"
    md_path.write_text(re.sub(r"^- \[ \] (Never say 'exclusive'\.)", r"- [x] \1", md, flags=re.M), encoding="utf-8")
    assert main(["build", "--config", str(cfg), "--out", str(tmp_path / "o")]) == 0
    for p in (tmp_path / "o").rglob("*"):
        if p.is_file() and p.name != "candidates.md":
            data = p.read_bytes()
            if p.suffix == ".zip":
                with zipfile.ZipFile(p) as z:
                    data = b"".join(z.read(n) for n in z.namelist()) + " ".join(z.namelist()).encode()
            assert b"orrina" not in data.lower() and "orrina" not in str(p).lower(), p


def test_scopes_json_never_lists_a_listed_name(tmp_path, capsys):
    src = _n3_export(tmp_path)
    cfg = tmp_path / "tonebank.toml"
    cfg.write_text('redact_names = ["Quorrina Velsthwaite"]\n', encoding="utf-8")
    assert main(["scopes", str(src), "--config", str(cfg), "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"scopes": []}


def test_drop_listed_checks_the_scope_name_and_every_keyword():
    found = [
        ScopeSuggestion("quorrina", ["Quorrina"], 4),
        ScopeSuggestion("acme", ["Acme", "Quorrina Velsthwaite Studio"], 3),
        ScopeSuggestion("tressilk", ["Tressilk"], 5),
        ScopeSuggestion("quorrina-velsthwaite", ["Q V"], 2),
    ]
    info: dict[str, str] = {}
    kept = drop_listed(found, [NAME], info)
    assert [s.name for s in kept] == ["tressilk"]
    assert "3 name(s)" in info["listed"] and "orrina" not in info["listed"]
    assert drop_listed(found, [], None) == found


def test_a_configured_scope_that_holds_a_listed_name_is_refused_without_printing_it():
    with pytest.raises(UserError) as e:
        parse_config({"redact_names": [NAME], "scopes": {"quorrina": {"keywords": ["Acme"]}}})
    assert "orrina" not in str(e.value) and "redact_names" in str(e.value)
    with pytest.raises(UserError):
        parse_config({"redact_names": [NAME], "default_scope": "Quorrina_Velsthwaite"})
    cfg = parse_config({"redact_names": [NAME], "scopes": {"tressilk": {"keywords": ["Quorrina Velsthwaite"]}}})
    assert cfg.scopes == {
        "tressilk": ["Quorrina Velsthwaite"]
    }  # a keyword is not written anywhere; only the name is checked


def test_build_refuses_a_scope_name_with_a_listed_name_and_hides_one_in_a_ticked_line():
    cfg = Config(redact_names=[NAME])
    with pytest.raises(UserError):
        guard_listed_names([Item("quorrina_velsthwaite", "Open with the date.", True)], cfg)
    notes: list[str] = []
    items = [
        Item("everywhere", "Sign off as Quorrina Velsthwaite.", True),
        Item("everywhere", "Sign off as Quorrina Velsthwaite.", False),
        Item("everywhere", "Open with the date.", True),
    ]
    out = guard_listed_names(items, cfg, notes)
    assert [i.text for i in out] == ["Sign off as [name].", "Sign off as Quorrina Velsthwaite.", "Open with the date."]
    assert "1 ticked line" in notes[0]
    assert guard_listed_names(items, Config()) is items


def test_name_parts_pattern_covers_each_word_of_three_letters_or_more():
    pat = compile_name_parts(["Tobrin K. Frennwick"])
    assert pat.sub("[name]", "Tobrin and Frennwick and K") == "[name] and [name] and K"


def test_a_hand_ticked_line_with_a_listed_name_reaches_no_skill_file(tmp_path):
    cfg = tmp_path / "tonebank.toml"
    cfg.write_text(f'redact_names = ["{NAME}"]\n', encoding="utf-8")
    src = tmp_path / "src"
    src.mkdir()
    (src / "conversations.json").write_text(json.dumps([chat("n4", ["Open with the date."])]), encoding="utf-8")
    assert main(["harvest", str(src), "--config", str(cfg), "--out", str(tmp_path / "o")]) == 0
    md = tmp_path / "o" / "candidates.md"
    md.write_text(md.read_text(encoding="utf-8").rstrip() + f"\n- [x] Sign off as {NAME}.\n", encoding="utf-8")
    assert main(["build", "--config", str(cfg), "--out", str(tmp_path / "o")]) == 0
    skill = next((tmp_path / "o" / "skills").rglob("SKILL.md")).read_text(encoding="utf-8")
    assert "Sign off as [name]." in skill and "orrina" not in skill.lower()


# ------------------------------------------------------------------ H3: folders that are linked or cannot be listed


def _export_in(d: Path, uid: str, text: str) -> None:
    d.mkdir(parents=True, exist_ok=True)
    (d / "conversations.json").write_text(json.dumps([chat(uid, [text], name=f"Chat {uid}")]), encoding="utf-8")


def _texts(tmp_path, *src):
    code, md, seen = run(tmp_path, *src, capsys=None)
    return code, re.findall(r"^- \[ \] (.*?) <!-- id:", md, re.M)


def test_a_symlinked_folder_is_read(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    _export_in(tmp_path / "elsewhere", "e1", "Never write 'synergy'.")
    (tmp_path / "elsewhere" / "call.md").write_text("User: Use short paragraphs.\nAssistant: Ok.\n", encoding="utf-8")
    os.symlink(tmp_path / "elsewhere", src / "linked")
    _export_in(src, "s1", "Open with the date.")
    code, lines = _texts(tmp_path, src)
    assert code == 0 and {"Never write 'synergy'.", "Use short paragraphs.", "Open with the date."} <= set(lines)


def test_a_link_that_points_back_up_the_tree_is_followed_once_and_named(tmp_path, capsys):
    src = tmp_path / "src"
    _export_in(src, "s1", "Open with the date.")
    (src / "sub").mkdir()
    (src / "sub" / "call.md").write_text("User: Use short paragraphs.\nAssistant: Ok.\n", encoding="utf-8")
    os.symlink(src, src / "sub" / "loop")
    os.symlink(src / "sub", src / "again")  # two links to one folder
    code, md, seen = run(tmp_path, src, capsys=capsys)
    assert code == 0
    got = re.findall(r"^- \[ \] (.*?) <!-- id:", md, re.M)
    assert got.count("Use short paragraphs.") == 1 and got.count("Open with the date.") == 1
    assert "the same folder as" in seen.err and "not read again" in seen.err


def test_a_folder_that_cannot_be_listed_is_named_in_a_warning(tmp_path, capsys, monkeypatch):
    src = tmp_path / "src"
    _export_in(src, "s1", "Open with the date.")
    (src / "private").mkdir()
    (src / "private" / "call.md").write_text("User: Use short paragraphs.\nAssistant: Ok.\n", encoding="utf-8")
    real = os.scandir

    def scandir(p="."):
        if str(p).endswith("private"):
            raise PermissionError(13, "Permission denied", str(p))
        return real(p)

    monkeypatch.setattr(os, "scandir", scandir)
    code, md, seen = run(tmp_path, src, capsys=capsys)
    assert code == 0 and "Open with the date." in md
    assert "private: cannot list this folder (Permission denied)" in seen.err


def test_a_hidden_folder_is_named_and_a_hidden_file_and_macosx_are_not(tmp_path, capsys):
    src = tmp_path / "src"
    _export_in(src, "s1", "Open with the date.")
    (src / ".hidden").mkdir()
    (src / ".hidden" / "call.md").write_text("User: Use short paragraphs.\nAssistant: Ok.\n", encoding="utf-8")
    (src / ".DS_Store").write_bytes(b"x")
    (src / "__MACOSX").mkdir()
    (src / "__MACOSX" / "._x").write_bytes(b"x")
    (src / "__MACOSX" / "junk.md").write_text("User: Resource fork text.\nAssistant: Ok.\n", encoding="utf-8")
    code, md, seen = run(tmp_path, src, capsys=capsys)
    assert code == 0 and "Use short paragraphs." not in md and "Resource fork" not in md
    assert ".hidden: hidden folder, not read" in seen.err
    assert "DS_Store" not in seen.err and "MACOSX" not in seen.err


def test_a_hidden_folder_inside_a_zip_is_named(tmp_path):
    z = tmp_path / "backup.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("conversations.json", json.dumps([chat("z1", ["Open with the date."])]))
        zf.writestr(".claude/projects/p/s.jsonl", "{}\n")
        zf.writestr("__MACOSX/conversations.json", json.dumps([chat("z2", ["Resource fork text."])]))
        zf.writestr("__MACOSX/._conversations.json", "x")
        zf.writestr(".DS_Store", "x")
    convs, warnings = parsers.load_zip(z)
    assert [c.turns[0].text for c in convs] == ["Open with the date."]
    assert [w for w in warnings if "hidden folder" in w] == [f"{z}:.claude: hidden folder inside the zip, not read"]
    assert not any("MACOSX" in w or "DS_Store" in w for w in warnings)


# ------------------------------------------------------------------ M1: precision first


def test_the_reviewers_45_keepers_the_30_of_round_23_and_my_72_are_unchanged():
    reviewer = [v[2] for v in V.V if v[1] == "keep"]
    assert len(reviewer) == 45 and len(keepers24.KEEPERS) >= 60
    for text in [*reviewer, *keepers24.KEEPERS]:
        assert redact(text) == text, text
    sys.path.insert(0, str(Path(__file__).parent))
    import review23_variants as V23

    r23 = [v[2] for v in V23.V if v[1] == "keep"]
    assert len(r23) == 30
    for text in r23:
        assert redact(text) == text, text


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("It costs 40 pounds.", "It costs [amount]."),
        ("Paid about 40 pounds.", "Paid about [amount]."),
        ("Budget: 3 000 pounds", "Budget: [amount]"),
        ("Pay 20 dollars now.", "Pay [amount] now."),
        ("It was 5 bucks.", "It was [amount]."),
        ("Fee £1.50 each.", "Fee [amount] each."),
        ("Only $5k left.", "Only [amount] left."),
        ("It costs $12 now.", "It costs [amount] now."),
        ("Only $5.50 left.", "Only [amount] left."),
        ("Write to shop.example.com now.", "Write to [url] now."),
        ("See www.example.org today.", "See [url] today."),
        ("Deliver to 14 Example Street today.", "Deliver to [address] today."),
        ("Deliver to 14 Example Walk please.", "Deliver to [address] please."),
        ("Address: 9 Upper Old Example Mews", "Address: [address]"),
        ("14 Example Court, ZZ1 1ZZ", "[address], [postcode]"),
        ("Ring 0113 496 0123 now.", "Ring [phone] now."),
        ("Send to ZZ1 1ZZ now.", "Send to [postcode] now."),
        ("Write to a.b@example.com now.", "Write to [email] now."),
    ],
)
def test_what_the_net_still_replaces_with_a_clear_signal(text, want):
    assert redact(text) == want


@pytest.mark.parametrize(
    "text",
    [
        "Use 2 pounds of flour.",
        "Costs 2 pounds of flour a week.",  # "of" after the number: a weight
        "He lost 5 pounds.",
        "Use $1 and $2 in sed.",
        "Set the gutter to 4p.",
        "Ring ISBN 0-306-40615-2 today.",
        "ISBN-10: 0-306-40615-2",
        "Cite 0-8044-2957-X now.",
        "a 3 Bed Terrace",
        "a 2 Day Drive",
        "the 3 Mile Walk",
        "Book the 14 Example Walk tour.",  # a weak street word with no cue
        "Use Z3 2GB uploads.",
        "Book the 2 Day Road trip.",
        "Deliver to the 3 Bed Street tour.",
        "logger.info and user.email and console.info",
        "self.app and window.store and config.site",
        "see example.london and shop.example.io",
    ],
)
def test_what_the_net_leaves_alone_for_the_sake_of_precision(text):
    assert redact(text) == text


def test_a_real_isbn_10_checksum_is_the_only_hyphenated_ten_digit_number_left_alone():
    assert redact("Ring 0113-496-0123 now.") == "Ring [phone] now."
    assert redact("ISBN 0-306-40615-2.") == "ISBN 0-306-40615-2."


def test_the_readme_gives_the_round_24_numbers():
    stats = _probe24(Path("/nonexistent"))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    n, bad = stats["best-stated"]
    assert f"{bad} of {n}" in readme
    assert "0 of the 45" in readme and "0 of the 30" in readme and "0 of the 72" in readme
    assert f"{len(keepers24.KEEPERS)}" == "72"


# ------------------------------------------------------------------ M2 and L2: a bad zip member is a warning


def _zip_with(path: Path, members: dict[str, bytes], stored: bool = False) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED) as zf:
        for n, b in members.items():
            zf.writestr(n, b)


GOOD = json.dumps([chat("g1", ["Open with the date."])]).encode()


def test_a_zip_member_with_a_bad_crc_is_a_warning_and_the_rest_is_read(tmp_path, capsys):
    src = tmp_path / "src"
    src.mkdir()
    (src / "conversations.json").write_bytes(GOOD)
    z = src / "notes.zip"
    _zip_with(
        z,
        {
            "call.md": b"User: Use short paragraphs.\nAssistant: Ok.\n",
            "ok.md": b"User: Never say 'leverage'.\nAssistant: Ok.\n",
        },
        stored=True,
    )
    raw = bytearray(z.read_bytes())
    at = raw.index(b"Use short paragraphs.")
    raw[at] ^= 0x20  # change a letter inside the stored member: its CRC no longer matches
    z.write_bytes(bytes(raw))
    code, md, seen = run(tmp_path, src, capsys=capsys)
    assert code == 0 and "Traceback" not in seen.err
    assert "Open with the date." in md and "Never say 'leverage'." in md
    assert "notes.zip:call.md: cannot be read from the zip" in seen.err and "Bad CRC" in seen.err


def test_a_password_protected_member_and_an_unsupported_compression_are_warnings(tmp_path, monkeypatch):
    z = tmp_path / "e.zip"
    _zip_with(
        z,
        {
            "conversations.json": GOOD,
            "locked.md": b"User: x.\nAssistant: y.\n",
            "odd.txt": b"User: z.\nAssistant: y.\n",
        },
    )
    real = zipfile.ZipFile.read

    def read(self, name, pwd=None):
        n = name.filename if hasattr(name, "filename") else name
        if n == "locked.md":
            raise RuntimeError(f"File '{n}' is encrypted, password required for extraction")
        if n == "odd.txt":
            raise NotImplementedError("compression type 9 (deflate64)")
        return real(self, name, pwd)

    monkeypatch.setattr(zipfile.ZipFile, "read", read)
    convs, warnings = parsers.load_zip(z)
    assert len(convs) == 1
    assert any("locked.md" in w and "password-protected" in w for w in warnings)
    assert any("odd.txt" in w and "NotImplementedError" in w for w in warnings)


def test_a_zip_holding_only_unreadable_members_is_named_not_an_abort(tmp_path, capsys):
    src = tmp_path / "src"
    src.mkdir()
    (src / "conversations.json").write_bytes(GOOD)
    z = src / "locked.zip"
    _zip_with(z, {"call.md": b"User: a.\nAssistant: b.\n"}, stored=True)
    raw = bytearray(z.read_bytes())
    raw[raw.index(b"User: a.")] ^= 0x20
    z.write_bytes(bytes(raw))
    code, md, seen = run(tmp_path, src, capsys=capsys)
    assert code == 0 and "Open with the date." in md and "locked.zip:call.md" in seen.err


def test_a_zip_with_a_broken_conversations_file_still_reads_the_rest(tmp_path):
    z = tmp_path / "old-export.zip"
    _zip_with(z, {"conversations.json": b"[ broken", "notes/call.md": b"User: Use short paragraphs.\nAssistant: Ok.\n"})
    convs, warnings = parsers.load_zip(z)
    assert [c.turns[0].text for c in convs] == ["Use short paragraphs."]
    assert any("conversations.json: not valid JSON" in w for w in warnings)


def test_a_corrupt_inner_zip_and_a_zip_with_a_damaged_directory_are_warnings(tmp_path):
    z = tmp_path / "outer.zip"
    _zip_with(z, {"conversations.json": GOOD, "inner.zip": b"PK\x03\x04 not really a zip"})
    convs, warnings = parsers.load_zip(z)
    assert len(convs) == 1 and any("inner.zip" in w for w in warnings)
    bad = tmp_path / "bad.zip"
    bad.write_bytes(b"PK\x05\x06" + b"\x00" * 18)  # an empty zip is fine; a broken one is a UserError, not a traceback
    with pytest.raises(UserError):
        parsers.load_zip(bad)


def test_the_zip_depth_limit_is_three_levels_and_the_fourth_is_named(tmp_path):
    blob = b""
    for lvl in (4, 3, 2, 1):
        members = {"conversations.json": json.dumps([chat(f"d{lvl}", [f"Rule from level {lvl}."])]).encode()}
        if blob:
            members[f"l{lvl + 1}.zip"] = blob
        z = tmp_path / f"l{lvl}.zip"
        _zip_with(z, members)
        blob = z.read_bytes()
    top = tmp_path / "top.zip"
    _zip_with(top, {"conversations.json": GOOD, "l1.zip": blob})
    convs, warnings = parsers.load_zip(top)
    got = sorted(c.turns[0].text for c in convs)
    assert got == ["Open with the date.", "Rule from level 1.", "Rule from level 2.", "Rule from level 3."]
    assert any("l4.zip" in w and "not read" in w for w in warnings)
    assert parsers.MAX_ZIP_DEPTH == 3


# ------------------------------------------------------------------ M3: a Claude Code projects folder reads sessions only


def _session(path: Path, uid: str, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ev = {
        "type": "user",
        "uuid": uid,
        "timestamp": "2026-03-01T10:00:00Z",
        "message": {"role": "user", "content": text},
    }
    path.write_text(json.dumps(ev) + "\n", encoding="utf-8")


def _projects_tree(root: Path) -> None:
    _session(root / "-home-dev-pindle" / "aaaa1111.jsonl", "u1", "Keep commit subjects short.")
    side = root / "-home-dev-pindle" / "aaaa1111"
    (side / "tool-results").mkdir(parents=True)
    (side / "tool-results" / "b0x1.txt").write_text("User: I want a refund now.\nAssistant: Sorry.\n", encoding="utf-8")
    (side / "notes.md").write_text("User: Another sentence nobody typed.\nAssistant: Ok.\n", encoding="utf-8")
    _session(side / "subagents" / "agent-1.jsonl", "u2", "A prompt an agent wrote.")
    if root.name == "projects":  # a folder called `projects` is recognised by its name, a copy by its side folders
        (root / "-home-dev-pindle" / "memory").mkdir()
        (root / "-home-dev-pindle" / "memory" / "MEMORY.md").write_text(
            "User: Memory file line.\nAssistant: Ok.\n", encoding="utf-8"
        )


@pytest.mark.parametrize("folder", ["projects", "claude-projects-copy"])
def test_a_projects_folder_as_a_source_reads_only_session_files(tmp_path, capsys, folder):
    root = tmp_path / folder
    _projects_tree(root)
    code, md, seen = run(tmp_path, root, capsys=capsys)
    assert code == 0
    assert "Keep commit subjects short." in md
    for nobody in ("refund", "nobody typed", "agent wrote", "Memory file"):
        assert nobody not in md
    assert "tool-results" in seen.err and "not session files" in seen.err and "Traceback" not in seen.err
    assert "b0x1.txt" in seen.err


def test_files_outside_a_projects_folder_are_still_read_as_transcripts(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "call.md").write_text("User: Use short paragraphs.\nAssistant: Ok.\n", encoding="utf-8")
    _session(src / "s.jsonl", "u9", "Open with the date.")
    code, lines = _texts(tmp_path, src)
    assert code == 0 and set(lines) == {"Use short paragraphs.", "Open with the date."}


# ------------------------------------------------------------------ L1, L5: byte-order marks, UTF-16, attachments


def test_a_byte_order_mark_in_the_middle_of_a_transcript_does_not_hide_a_turn(tmp_path):
    f = tmp_path / "joined.md"
    f.write_bytes(
        "\ufeffUser: Use short paragraphs.\nAssistant: Ok.\n\ufeffUser: Never write 'leverage'.\nAssistant: Ok.\n".encode()
    )
    code, lines = _texts(tmp_path, f)
    assert set(lines) == {"Use short paragraphs.", "Never write 'leverage'."}


def test_utf16_without_a_byte_order_mark_is_read_and_named(tmp_path, capsys):
    f = tmp_path / "call.txt"
    f.write_bytes("User: Use short paragraphs.\nAssistant: Ok.\n".encode("utf-16-le"))
    g = tmp_path / "call2.txt"
    g.write_bytes("User: Never write 'leverage'.\nAssistant: Ok.\n".encode("utf-16-be"))
    code, md, seen = run(tmp_path, tmp_path, capsys=capsys)
    assert "Use short paragraphs." in md and "Never write 'leverage'." in md
    assert "without a byte-order mark" in seen.err


def test_attachments_are_counted_in_a_warning(tmp_path, capsys):
    raw = chat("a1", ["Use this guide."])
    raw["chat_messages"][0]["attachments"] = [{"extracted_content": "Never use the word synergy."}]
    src = tmp_path / "src"
    src.mkdir()
    (src / "conversations.json").write_text(json.dumps([raw]), encoding="utf-8")
    code, md, seen = run(tmp_path, src, capsys=capsys)
    assert "Use this guide." in md and "synergy" not in md
    assert "1 of your message(s) carry attachments" in seen.err


# ------------------------------------------------------------------ the undated copy of a dated line


def test_an_undated_copy_of_a_dated_line_adds_no_date_and_does_not_move_the_line(tmp_path):
    dated = chat("d1", ["Use short paragraphs."], name="Dated chat", start="2026-03-01T10:00:00Z")
    later = chat("d2", ["Never write 'leverage'."], name="Later chat", start="2026-05-01T10:00:00Z")
    src = tmp_path / "src"
    src.mkdir()
    (src / "conversations.json").write_text(json.dumps([dated, later]), encoding="utf-8")
    (src / "call.md").write_text("User: Use short paragraphs.\nAssistant: Ok.\n", encoding="utf-8")
    code, md, _ = run(tmp_path, src)
    order = [m for m in re.findall(r"^- \[ \] (.*?) <!--", md, re.M)]
    assert order == ["Use short paragraphs.", "Never write 'leverage'."]
    assert "said 2 times: 2026-03-01, undated" in md


# ------------------------------------------------------------------ the review 24 data sets


def _load24(name):
    d = FIX / name
    if name == "L":
        convs = parsers.load_source(d / "dl")[0] + parsers.load_claude_code(d / "claude-home")[0]
    else:
        convs = parsers.load_source(d / "export.zip")[0] + parsers.load_source(d / "transcripts")[0]
        convs += parsers.load_claude_code(d / "claude-code")[0]
    return convs, load_config(d / f"{name}.toml")


def test_every_occurrence_of_the_review_24_sets_is_listed_exactly_with_its_date():
    truth = json.loads((FIX / "truth.json").read_text(encoding="utf-8"))
    lines = {}
    for name in "LK":
        convs, cfg = _load24(name)
        cfg.redact_names = V.NAMES
        for ln in harvest(convs, cfg).lines:
            lines[(name, ln.scope, ln.text)] = ln
    rows = [t for t in truth if not t["copy"]]
    assert len(rows) == 421
    missing = [t["expected"] for t in rows if (t["set"], t["scope"], " ".join(t["expected"].split())) not in lines]
    assert not missing, missing[:5]
    for t in rows:
        ln = lines[(t["set"], t["scope"], " ".join(t["expected"].split()))]
        want = t["date"] or ""
        assert want in ln.dates or any(d.startswith(want[:10]) for d in ln.dates), (t["expected"], want, ln.dates)


def test_the_review_24_claude_home_reads_sessions_only_and_names_the_rest(capsys, tmp_path):
    code, md, seen = run(tmp_path, FIX / "L" / "dl", "--claude-code-dir", FIX / "L" / "claude-home", capsys=capsys)
    assert code == 0 and "Traceback" not in seen.err
    assert "tool-results" not in md


# ------------------------------------------------------------------ the guide agrees with itself


def test_the_guide_says_a_bare_shorter_does_not_replace_a_numeric_limit():
    guide = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert guide == (ROOT / "src" / "tonebank" / "guide.md").read_text(encoding="utf-8")
    assert "it would replace the email limit too" not in guide
    assert 'If it were just "Shorter.", it would not replace the email limit' in guide
    assert "A general line does not replace a rule that names a kind" in guide


def test_the_guide_has_the_round_24_rules():
    guide = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    for phrase in (
        "keep the business's own name",
        "reword it so it keeps the rule and drops the details",
        "An occasion is not a kind",
        "`writing: headline`",
        "ask whether that business needs a scope of its own",
        "a general one reaches a ban that names a kind only as rule 7 says",
        "`undated` is listed among the dates",
        "**21.",
        "**22.",
    ):
        assert phrase in guide, phrase


def test_guide_example_numbers_run_without_a_gap():
    guide = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    nums = [int(n) for n in re.findall(r"^\*\*(\d+)\. ", guide.split("## Worked examples")[1], re.M)]
    assert nums == list(range(1, 23))


def test_a_copy_of_a_fixture_tree_is_not_changed_by_reading_it(tmp_path):
    before = sorted(str(p.relative_to(FIX)) for p in FIX.rglob("*"))
    copy = tmp_path / "f"
    shutil.copytree(FIX, copy, symlinks=True)
    run(tmp_path, copy / "L" / "dl")
    assert sorted(str(p.relative_to(copy)) for p in copy.rglob("*")) == before


def test_a_name_in_two_chat_titles_and_typed_at_the_start_of_sentences_is_suggested():
    """A name that heads two chat titles and is typed in both chats is a business (the title floor is two)."""
    chats = [
        chat("t1", ["Pennick listing for the flat.", "Keep it short."], name="Pennick listing"),
        chat("t2", ["Pennick newsletter for May.", "No emojis."], name="Pennick newsletter"),
        chat("t3", ["Find a flat walk."], name="Weekend walk"),
        chat("t4", ["Make it funny."], name="Birthday card"),
        chat("t5", ["One page."], name="Fix my CV"),
        chat("t6", ["Thank them."], name="Thanks note"),
    ]
    found = suggest_scopes(parsers.parse_claude_ai_data(chats)[0], None)
    assert [k for sg in found for k in sg.keywords] == ["Pennick"]


def test_review_24_lines_are_in_order_dated_first_then_undated():
    for name in "LK":
        convs, cfg = _load24(name)
        by_scope = {}
        for ln in harvest(convs, cfg).lines:
            by_scope.setdefault(ln.scope, []).append(ln)
        for lines in by_scope.values():
            last, undated = "", False
            for ln in lines:
                d = next((x for x in reversed(ln.dates) if x), "")[:10]
                if not d:
                    undated = True
                    continue
                assert not undated and d >= last, (ln.text, d, last)
                last = d


def test_a_tool_results_folder_is_never_read_even_with_no_session_beside_it(tmp_path, capsys):
    src = tmp_path / "src"
    (src / "tool-results").mkdir(parents=True)
    (src / "tool-results" / "x.txt").write_text("User: I want a refund now.\nAssistant: Sorry.\n", encoding="utf-8")
    (src / "call.md").write_text("User: Use short paragraphs.\nAssistant: Ok.\n", encoding="utf-8")
    code, md, seen = run(tmp_path, src, capsys=capsys)
    assert "Use short paragraphs." in md and "refund" not in md
    assert "tool-results" in seen.err and "x.txt" in seen.err


def test_an_item_with_a_dated_and_an_undated_time_shows_the_dated_one():
    from tonebank.candidates import Item as CandItem

    assert CandItem("s", "t", False, "id", ["2026-03-01", ""]).date == "2026-03-01"
    assert CandItem("s", "t", False, "id", [""]).date == ""
