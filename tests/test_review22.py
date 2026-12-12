"""Fixes after the round 22 review: copies of a chat inside one source are all read, a folder is read for everything in
it, titles are redacted before they are cut, the redaction covers the common forms of what it states and leaves
look-alikes alone, scopes are never capped or dropped for coverage, and undated chats do not depend on the order the
sources were given in. Invented data only."""

import json
import unicodedata
import zipfile

import pytest

from tonebank import parsers
from tonebank.cli import main
from tonebank.config import Config
from tonebank.harvest import harvest
from tonebank.models import Conversation, Turn
from tonebank.redact import redact, redact_cut
from tonebank.scopes import suggest_scopes

NAME = "Bérangère Tolliday"
CFG = Config(redact_names=[NAME, "Quennock"])


def listed(path):
    import re

    return re.findall(r"^- \[ \] (.*?) <!-- id:", path.read_text(encoding="utf-8"), re.M)


def claude_ai_chat(uuid, msgs, name="Brindle shop"):
    return {
        "uuid": uuid,
        "name": name,
        "created_at": "2026-03-01T10:00:00Z",
        "chat_messages": [
            {"uuid": f"{uuid}-{i}", "sender": who, "created_at": f"2026-03-0{i + 1}T10:00:00Z", "text": text}
            for i, (who, text) in enumerate(msgs)
        ],
    }


MARCH = [("human", "Email for the Brindle shop."), ("assistant", "Ok."), ("human", "No emojis.")]
JUNE = [*MARCH, ("assistant", "Ok."), ("human", "Emojis are fine now.")]


def run(tmp_path, *sources, extra=()):
    out = tmp_path / "out"
    code = main(["harvest", *map(str, sources), "--out", str(out), "--force", *extra])
    return code, listed(out / "candidates.md")


# ---------------------------------------------------------------- H1: copies and mixed folders


def test_two_snapshots_of_a_chat_in_one_folder_list_every_message(tmp_path):
    d = tmp_path / "export"
    d.mkdir()
    (d / "conversations.json").write_text(json.dumps([claude_ai_chat("c1", MARCH)]))
    (d / "conversations-2.json").write_text(json.dumps([claude_ai_chat("c1", JUNE)]))
    code, lines = run(tmp_path, d)
    assert code == 0 and lines == ["Email for the Brindle shop.", "No emojis.", "Emojis are fine now."]


@pytest.mark.parametrize("order", [(MARCH, JUNE), (JUNE, MARCH)])
def test_two_snapshots_in_one_zip_list_every_message_in_either_order(tmp_path, order):
    z = tmp_path / "e.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("conversations.json", json.dumps([claude_ai_chat("c1", order[0])]))
        zf.writestr("conversations-2.json", json.dumps({"conversations": [claude_ai_chat("c1", order[1])]}))
    code, lines = run(tmp_path, z)
    assert code == 0 and sorted(lines) == sorted(["Email for the Brindle shop.", "No emojis.", "Emojis are fine now."])


def test_snapshots_are_one_chat_and_stay_in_one_scope(tmp_path, capsys):
    from tonebank.config import load_config

    (tmp_path / "t.toml").write_text('[scopes.brindle]\nkeywords = ["Brindle"]\n[scopes.other]\nkeywords = ["Zorp"]\n')
    cfg = load_config(tmp_path / "t.toml")
    short = claude_ai_chat("c1", MARCH, name="Chat")
    longer = claude_ai_chat("c1", [*JUNE, ("assistant", "Ok."), ("human", "Zorp Brindle Brindle.")], name="Chat")
    convs, _ = parsers.parse_claude_ai_data([short, longer])
    res = harvest(convs, cfg)
    assert res.conversations == 1
    assert len({ln.scope for ln in res.lines}) == 1


def test_a_folder_with_an_export_and_transcripts_reads_both(tmp_path, capsys):
    d = tmp_path / "mix"
    (d / "notes").mkdir(parents=True)
    (d / "conversations.json").write_text(json.dumps([claude_ai_chat("c1", MARCH)]))
    (d / "notes" / "brief.md").write_text("User: Sign off 'Ta, Brindle'.\nAssistant: Ok.\n")
    code, lines = run(tmp_path, d)
    assert code == 0 and "Sign off 'Ta, Brindle'." in lines and "No emojis." in lines
    assert "2 conversations (1 claude.ai, 1 transcript)" in capsys.readouterr().out


def test_a_folder_with_sessions_and_transcripts_reads_both(tmp_path):
    d = tmp_path / "mix"
    (d / "p").mkdir(parents=True)
    ev = {
        "type": "user",
        "timestamp": "2026-04-01T10:00:00Z",
        "uuid": "u1",
        "message": {"role": "user", "content": "Short."},
    }
    (d / "p" / "s.jsonl").write_text(json.dumps(ev) + "\n")
    (d / "brief.txt").write_text("User: Sign off 'Ta, Brindle'.\nAssistant: Ok.\n")
    code, lines = run(tmp_path, d)
    assert code == 0 and sorted(lines) == ["Short.", "Sign off 'Ta, Brindle'."]


def test_a_file_that_cannot_be_read_is_named_in_a_warning(tmp_path, capsys):
    d = tmp_path / "mix"
    d.mkdir()
    (d / "conversations.json").write_text(json.dumps([claude_ai_chat("c1", MARCH)]))
    (d / "empty.md").write_text("no markers here\n")
    z = tmp_path / "z.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("conversations.json", json.dumps([claude_ai_chat("c2", MARCH)]))
        zf.writestr("notes/pic.png", "not text")
    assert run(tmp_path, d, z)[0] == 0
    cap = capsys.readouterr()
    err = cap.err
    assert "2 warnings about files or lines that were not read" in cap.out
    assert "empty.md" in err and "not read" in err and "inside the zip were not read" in err and "pic.png" in err


# ---------------------------------------------------------------- H2: titles are redacted before they are cut


def _unnamed(text):
    chat = claude_ai_chat("t1", [("human", text)], name="")
    convs, _ = parsers.parse_claude_ai_data([chat])
    return harvest(convs, CFG)


def _title(res):
    return res.lines[0].chats[0]


def test_an_email_across_the_cut_of_an_unnamed_chat_title_is_redacted():
    res = _title(_unnamed("Please draft the Brindle reply for accounts.team@brindlehouse.example.com about it."))
    assert "accounts" not in res and "brindlehouse" not in res and "[email]" in res


def test_a_listed_name_across_the_cut_is_redacted_and_no_placeholder_is_cut_in_half():
    t = _title(_unnamed("Please draft a short Brindle thank-you note to " + NAME + " for the order."))
    assert "Bér" not in t and "Tol" not in t
    for text in ("x" * 55 + " accounts@example.com later", "x" * 56 + " 07700 900461 later", "y" * 52 + " " + NAME):
        t = _title(_unnamed(text))
        assert "[" not in t.replace("[email]", "").replace("[phone]", "").replace("[name]", ""), t
        assert len(t) <= 63


def test_titles_of_transcripts_and_sessions_are_cut_after_redaction(tmp_path):
    d = tmp_path / "src"
    d.mkdir()
    text = "Please draft the Brindle reply for accounts.team@brindlehouse.example.com about the late order."
    (d / "a.md").write_text(f"User: {text}\nAssistant: Ok.\n")
    ev = {
        "type": "user",
        "timestamp": "2026-04-01T10:00:00Z",
        "uuid": "u1",
        "message": {"role": "user", "content": text},
    }
    (d / "b.jsonl").write_text(json.dumps(ev) + "\n")
    convs, _ = parsers.load_source(d)
    res = harvest(convs, CFG)
    titles = {c for ln in res.lines for c in ln.chats}
    assert titles and not any("accounts" in t or "brindlehouse" in t for t in titles)


def test_named_title_of_200_characters_is_redacted_before_the_cut():
    title = "t" * 190 + " " + "someone.private@example.com and more"
    chat = claude_ai_chat("n1", [("human", "Hello there.")], name=title)
    convs, _ = parsers.parse_claude_ai_data([chat])
    t = harvest(convs, CFG).lines[0].chats[0]
    assert "someone" not in t and "private" not in t and len(t) <= 203


def test_redact_cut_never_cuts_inside_a_placeholder():
    text = "a" * 10 + " bee@example.com " + "b" * 20
    for limit in range(8, 30):
        out = redact_cut(text, limit, CFG.redact_names)
        assert "bee" not in out and out.count("[") == out.count("]"), (limit, out)


def test_text_longer_than_the_scan_limit_is_not_cut_inside_an_email():
    text = "w " * 4999 + "xyz bee@example.com tail"
    out = redact(text)
    assert "bee@" not in out and "example" not in out


# ---------------------------------------------------------------- H3: the common forms of each category


@pytest.mark.parametrize(
    "text,gone",
    [
        ("Send it to ZZ1  1ZZ please.", ["ZZ1"]),
        ("Postcode: ZZ1\t\t1ZZ.", ["1ZZ"]),
        ("The sampler costs 12,50 € now.", ["12,50"]),
        ("Postage is 4€ flat.", ["4€"]),
        ("Samples are 50p each.", ["50p"]),
        ("Add 80 pence for the gift tag.", ["80"]),
        ("The big order was € 1.234,56 in total.", ["1.234", ",56"]),
        ("Thank " + unicodedata.normalize("NFD", NAME) + " for the order.", ["Tolliday", "Toll"]),
        ("Thank " + unicodedata.normalize("NFC", NAME.upper()) + " for the order.", ["TOLLIDAY"]),
        ("Write to zoë.quennick@example.com today.", ["zoë", "quennick"]),
        ("Ring 07700–900–461 after six.", ["900", "461"]),
        ("Ring 01632/960118 after six.", ["960118"]),
        ("Ring 07700.900.461 after six.", ["900"]),
        ("Ring +44 (0) 7700 900 462 after six.", ["900"]),
        ("Deliver to 14 Élise Road.", ["Élise", "Road"]),
        ("Deliver to 9 Upper Old Mill Bank Lane.", ["Mill", "Lane"]),
        ("Deliver to 14–16 Example Street.", ["Example", "14", "16"]),
    ],
)
def test_reviewer_forms_are_redacted(text, gone):
    out = redact(text, CFG.redact_names)
    assert all(g not in out for g in gone), out


@pytest.mark.parametrize(
    "text",
    [
        "Invoice numbers are 7 digits, like 0004512.",
        "Round 0.1234567 to two places.",
        "Pi is 3.14159265358979 in the maths poster.",
        "We support version 10.0.40417.1234 and later.",
        "Write dates as 01 03 2026 on the forms.",
        "Write a billion as 1 000 000 000 in the report.",
        "The sale runs 01.03-05.03.2026.",
        "We have 3 walled gardens to show.",
        "Our 3 tea gardens are in the hills.",
        "Write it in Frobnic.NET, not Wibblet.io.",
        "Write dates as 12.03.2026.",
        "Use 1,500 not 1500.",
        "Line spacing 1.15.",
        "Version 2.3.1 is current.",
        "Dates like 2026-03-01.",
        "Use 09:30 not 9.30am and 9p.m.",
        "Discounts of 12.5% at most.",
        "Use ticket refs like 00451.",
        "Keep 3 short paragraphs.",
        "Pick 12 mill lane.",
    ],
)
def test_look_alikes_are_not_redacted(text):
    assert redact(text, CFG.redact_names) == text


@pytest.mark.parametrize(
    "text,out",
    [
        ("Ring 01632 960118.", "Ring [phone]."),  # 11 digits
        ("Ring 020 7946 0958.", "Ring [phone]."),  # 11 digits, a short area code
        ("Ring 01632 96011.", "Ring 01632 96011."),  # two groups only: not a phone shape
        ("Ring 0163 296 011.", "Ring [phone]."),  # 10 digits, the shortest 0-led number
        ("Ring 0163 296 01.", "Ring 0163 296 01."),  # 9 digits
        ("Ring +44 7700 900461.", "Ring [phone]."),
        ("Ring 1234567890.", "Ring 1234567890."),
        ("Ring 0044 7700 900461.", "Ring [phone]."),
    ],
)
def test_phone_digit_counts(text, out):
    assert redact(text) == out


def test_only_a_lower_case_bare_domain_is_a_url():
    assert redact("See shop.example.com or www.Example.NET or https://Example.COM/x.") == "See [url] or [url] or [url]"
    assert redact("See Example.com.") == "See Example.com."


def test_a_street_word_must_start_with_a_capital():
    assert redact("14 Example street") == "14 Example street"
    assert redact("14 Example Street") == "[address]"
    assert redact("14 EXAMPLE STREET") == "[address]"
    assert redact("3 big Park Lane") == "3 big Park Lane"


# ---------------------------------------------------------------- M2: scopes


def _chat(i, title, texts):
    turns = []
    for t in texts:
        turns += [Turn("human", t), Turn("assistant", "Ok.")]
    return Conversation(f"c{i}", title, None, turns, "claude.ai")


def test_thirteen_businesses_are_all_suggested():
    names = ["Cobbanet", "Lirabel", "Saffrell", "Zellicot", "Brovane", "Fallowick", "Inglenet", "Kestrin", "Plenhallow",
             "Quorran", "Rookwyn", "Ombrell", "Thraxby"]  # fmt: skip
    chats = []
    for name in names:
        for k in range(3):
            chats.append(_chat(len(chats), f"{name} note {k}", [f"Write a note for {name} {k}.", "Keep it warm."]))
    got = suggest_scopes(chats, Config())
    assert sorted(k for s in got for k in s.keywords) == sorted(names)


def test_two_businesses_in_seven_of_twenty_nine_chats_both_get_a_scope():
    chats = []
    for k in range(4):
        chats.append(
            _chat(len(chats), f"Corvantle letter {k}", [f"Write to the Corvantle client {k}.", "More formal."])
        )
    for k in range(3):
        chats.append(_chat(len(chats), f"Pellimore post {k}", [f"Post for Pellimore number {k}.", "Be casual."]))
    topics = ["bread", "trains", "a garden", "the moon", "knitting", "tides"]
    while len(chats) < 29:
        chats.append(
            _chat(
                len(chats),
                f"Chat about {topics[len(chats) % 6]} {len(chats)}",
                [f"Tell me about {topics[len(chats) % 6]}."],
            )
        )
    info: dict[str, str] = {}
    got = suggest_scopes(chats, Config(), info=info)
    assert sorted(k for s in got for k in s.keywords) == ["Corvantle", "Pellimore"], info


# ---------------------------------------------------------------- L1 and L3


def _session(tmp_path, events):
    d = tmp_path / "s"
    d.mkdir(exist_ok=True)
    (d / "s.jsonl").write_text("\n".join(json.dumps(e) for e in events) + "\n")
    return parsers.load_claude_code(d)[0]


def _user(text, uid, **kw):
    return {
        "type": "user",
        "timestamp": "2026-04-01T10:00:00Z",
        "uuid": uid,
        "message": {"role": "user", "content": text},
        **kw,
    }


def test_one_sentence_typed_twice_in_a_message_with_an_id_is_said_twice(tmp_path):
    convs = _session(tmp_path, [_user("Use 'tea' not 'tisane'. Use 'tea' not 'tisane'.", "u1")])
    (ln,) = harvest(convs, Config()).lines
    assert len(ln.dates) == 2


def test_lines_shown_only_in_the_transcript_are_not_read(tmp_path):
    convs = _session(tmp_path, [_user("Short.", "u1"), _user("Shown only here.", "u2", isVisibleInTranscriptOnly=True)])
    assert [ln.text for ln in harvest(convs, Config()).lines] == ["Short."]


def test_undated_chats_come_out_in_the_same_order_whatever_order_the_sources_are_given(tmp_path):
    for name, text in (("north", "North first."), ("south", "South second.")):
        (tmp_path / name).mkdir()
        (tmp_path / name / "plan.md").write_text(f"User: {text}\nAssistant: Ok.\n")
    a = run(tmp_path, tmp_path / "north" / "plan.md", tmp_path / "south" / "plan.md")[1]
    b = run(tmp_path, tmp_path / "south" / "plan.md", tmp_path / "north" / "plan.md")[1]
    assert a == b == ["North first.", "South second."]
    ids = lambda c: [x.id for x in harvest(c, Config()).lines]  # noqa: E731
    c1, _ = parsers.load_source(tmp_path / "north" / "plan.md")
    c2, _ = parsers.load_source(tmp_path / "south" / "plan.md")
    assert ids(c1 + c2) == ids(c2 + c1) or sorted(ids(c1 + c2)) == sorted(ids(c2 + c1))


def test_writing_value_can_be_any_short_name_and_builds_its_own_section(tmp_path):
    from tonebank import candidates as cand
    from tonebank.build import collect_rules

    text = (
        "# tonebank candidates\n\n<!-- tonebank:candidates v3 -->\n\n## Scope: bakery\n\n"
        '- [x] Keep it under 40 words. <!-- id:aaaaaaa1 -->\n  - date: 2026-01-01\n  - chat: "A"\n  - writing: Subject  Line\n'
        '- [x] Use two paragraphs at most. <!-- id:aaaaaaa2 -->\n  - date: 2026-01-02\n  - chat: "B"\n  - writing: newsletter\n'
        '- [x] Say it plainly. <!-- id:aaaaaaa3 -->\n  - date: 2026-01-03\n  - chat: "C"\n'
    )
    items = cand.parse(text)[0]
    assert [i.writing for i in items] == ["subject line", "newsletter", "general"]
    assert set(collect_rules(items)) == {("bakery", "subject line"), ("bakery", "newsletter"), ("bakery", "general")}


# ---------------------------------------------------------------- the reviewer's held-out data: 256 occurrences

FIX = __import__("pathlib").Path(__file__).parent / "fixtures" / "review22"


def _load(name):
    from tonebank.config import load_config

    d = FIX / name
    cfg = load_config(d / "tonebank.toml")
    convs = parsers.load_source(d / "export.zip")[0]
    if (d / "transcripts").is_dir():
        convs += parsers.load_source(d / "transcripts")[0]
    if (d / "claude-code").is_dir():
        convs += parsers.load_claude_code(d / "claude-code")[0]
    return convs, cfg


def test_every_occurrence_of_the_review_22_data_is_listed_exactly_in_its_scope_with_its_date():
    truth = json.loads((FIX / "truth.json").read_text(encoding="utf-8"))
    lines = {}
    for name in "abk":
        convs, cfg = _load(name)
        for ln in harvest(convs, cfg).lines:
            lines[(name, ln.scope, ln.text)] = ln
    rows = [t for t in truth if not t["copy"]]
    assert len(rows) == 256
    missing = [t["expected"] for t in rows if (t["set"], t["scope"], " ".join(t["expected"].split())) not in lines]
    assert not missing, missing[:5]
    for t in rows:
        ln = lines[(t["set"], t["scope"], " ".join(t["expected"].split()))]
        want = t["date"] if t["date"] else ""
        assert want in ln.dates or any(d.startswith(want[:10]) for d in ln.dates), (t["expected"], want, ln.dates)
    # the redaction the reviewer expected is the redaction made: nothing sensitive is in any listed line
    for key in lines:
        for secret in ("@example.com", "07700 900", "ZZ1 1ZZ", "Tolliday", "Quennock", "Ørvelund"):
            assert secret not in key[2], key


def test_white_space_is_collapsed_before_redaction(tmp_path):
    src = tmp_path / "a.md"
    src.write_text("User: It costs £  5 and 4  € and 12,50   € now.\nAssistant: Ok.\n", encoding="utf-8")
    lines = run(tmp_path, src)[1]
    assert lines == ["It costs [amount] and [amount] and [amount] now."]


def test_a_short_plus_number_is_not_a_phone():
    assert redact("Ring +1 234.") == "Ring +1 234."
    assert redact("Ring +44 7700 900461.") == "Ring [phone]."


def test_copies_of_a_chat_all_go_to_the_scope_of_the_fullest_copy():
    from tonebank.config import parse_config

    cfg = parse_config({"scopes": {"alpha": {"keywords": ["Alpha"]}, "beta": {"keywords": ["Beta"]}}})
    short = claude_ai_chat("c1", [("human", "Write for Alpha."), ("assistant", "Ok.")], name="Chat")
    longer = claude_ai_chat(
        "c1",
        [
            ("human", "Write for Alpha."),
            ("assistant", "Ok."),
            ("human", "Beta Beta Beta, shorter."),
            ("assistant", "Ok."),
        ],
        name="Chat",
    )
    convs, _ = parsers.parse_claude_ai_data([short])
    convs += parsers.parse_claude_ai_data([longer])[0]
    res = harvest(convs, cfg)
    assert {ln.scope for ln in res.lines} == {"beta"} and len(res.lines) == 2


def test_an_email_that_straddles_the_scan_limit_is_not_cut_in_half():
    text = "w " * 4997 + "bee@example.com tail"
    out = redact(text)
    assert "bee" not in out and "exam" not in out


def test_short_digit_runs_after_a_plus_are_not_phones():
    assert redact("Code +44 12345.") == "Code +44 12345."
