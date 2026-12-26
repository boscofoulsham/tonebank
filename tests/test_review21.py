"""Fixes after the round 21 review: nothing is dropped (no noise filter), same-named files and shared session ids lose
nothing, Claude Code words are kept, addresses and name variants are redacted, numbers are not, a message without a time
keeps its place, consecutive messages keep their own dates, and every business gets a scope."""

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from tonebank import candidates as cand
from tonebank import parsers
from tonebank.config import Config, load_config
from tonebank.harvest import harvest, line_key
from tonebank.models import Conversation, Turn
from tonebank.redact import redact
from tonebank.scopes import suggest_scopes

FIX = Path(__file__).parent / "fixtures" / "review21"


def D(day, hh=10, mm=0, month=3):
    return datetime(2026, month, day, hh, mm, tzinfo=timezone.utc)


def chat(cid, title, msgs, created=None, source="claude.ai"):
    return Conversation(cid, title, created, [Turn(*m) if len(m) > 2 else Turn(m[0], m[1]) for m in msgs], source)


def texts(convs, cfg=None, **kw):
    return [x.text for x in harvest(convs, cfg or Config(), **kw).lines]


# ---------------------------------------------------------------- the reviewer's held-out data: 284 of 284


def load(name):
    d = FIX / name
    cfg = load_config(d / "tonebank.toml")
    convs = parsers.load_source(d / "export.zip")[0]
    if (d / "transcripts").is_dir():
        convs += parsers.load_source(d / "transcripts")[0]
    if (d / "claude-code").is_dir():
        convs += parsers.load_claude_code(d / "claude-code")[0]
    return convs, cfg


def test_every_sentence_of_the_review_21_data_is_listed_exactly_in_the_right_scope_with_its_date():
    truth = json.loads((FIX / "truth.json").read_text())
    assert len(truth) == 284
    lost, wrong_date = [], []
    by_set = {}
    for name in "abk":
        convs, cfg = load(name)
        by_set[name] = harvest(convs, cfg).lines
    for row in truth:
        want = row["expected"]
        if row.get("addr"):
            want = "Returns go to [address], [postcode]."  # an address is redacted
        hits = [x for x in by_set[row["set"]] if x.scope == row["scope"] and x.text == line_key(want)]
        if not hits:
            lost.append((row["set"], want))
            continue
        if "(chat date)" in row["date"]:
            continue  # the reviewer expected the chat's day; a message without a time now takes its neighbour's
        if not any(d.startswith(row["date"]) for h in hits for d in h.dates):
            wrong_date.append((row["set"], want, row["date"], hits[0].dates))
    assert lost == []
    assert wrong_date == [], wrong_date[:3]


def test_the_long_running_chat_keeps_its_own_turn_order_when_one_message_has_no_time():
    convs, cfg = load("a")
    lines = [x for x in harvest(convs, cfg).lines if x.scope == "ombrisk"]
    order = [x.text for x in lines]
    i = next(n for n, t in enumerate(order) if t.startswith("Actually, never say 'rustic' at all"))
    j = next(n for n, t in enumerate(order) if t.startswith("'Rustic' is fine for the seconds range"))
    assert j < i
    assert lines[i].dates[-1].endswith("(estimated)")


# ---------------------------------------------------------------- identity: nothing is dropped as a duplicate chat


def test_transcripts_with_the_same_file_name_in_different_folders_are_both_read(tmp_path):
    for sub, said in (("spring", "Never say rustic."), ("autumn", "Rustic is fine again.")):
        (tmp_path / sub).mkdir()
        (tmp_path / sub / "notes.md").write_text(f"User: Write a note.\n\nAssistant: Sure.\n\nUser: {said}\n")
    convs, _ = parsers.load_source(tmp_path)
    assert len({c.id for c in convs}) == 2
    got = texts(convs)
    assert "Never say rustic." in got and "Rustic is fine again." in got


def _event(kind, sid, ts, text, uid=None):
    ev = {"type": kind, "sessionId": sid, "timestamp": ts}
    if kind == "user":
        ev["message"] = {"role": "user", "content": text}
    else:
        ev["message"] = {"role": "assistant", "content": [{"type": "text", "text": "Done."}]}
    if uid:
        ev["uuid"] = uid
    return json.dumps(ev)


def test_claude_code_files_that_share_a_session_id_are_each_read_in_full(tmp_path):
    sid = "11111111-2222-4333-8444-555555555555"
    d = tmp_path / "-home-dev-shop"
    d.mkdir()
    first = [
        _event("user", sid, "2026-03-01T10:00:00Z", "Write the changelog.", "u1"),
        _event("assistant", sid, "2026-03-01T10:00:30Z", "", "a1"),
        _event("user", sid, "2026-03-01T10:01:00Z", "No emojis in the changelog.", "u2"),
    ]
    resumed = [*first, _event("assistant", sid, "2026-03-01T10:01:30Z", "", "a2"),
               _event("user", sid, "2026-03-02T09:00:00Z", "Emojis are fine in the changelog now.", "u3")]  # fmt: skip
    (d / "a-first.jsonl").write_text("\n".join(first))
    (d / "b-resumed.jsonl").write_text("\n".join(resumed))
    convs, _ = parsers.load_claude_code(tmp_path)
    res = harvest(convs, Config())
    got = [x.text for x in res.lines]
    assert got == ["Write the changelog.", "No emojis in the changelog.", "Emojis are fine in the changelog now."]
    assert res.sentences == 3  # the history the resumed file repeats has the same message ids, so it counts once
    assert all(len(x.dates) == 1 for x in res.lines)


def test_a_claude_ai_chat_in_two_exports_is_one_chat_and_the_longer_export_adds_its_new_messages():
    old = chat("c1", "T", [("human", "Never say rustic.", D(1), "m1"), ("assistant", "ok", D(1), "m2")])
    new = chat(
        "c1",
        "T",
        [("human", "Never say rustic.", D(1), "m1"), ("assistant", "ok", D(1), "m2"),
         ("human", "Rustic is fine again.", D(9), "m3")],
    )  # fmt: skip
    res = harvest([old, new], Config())
    assert [(x.text, x.dates) for x in res.lines] == [
        ("Never say rustic.", ["2026-03-01"]),
        ("Rustic is fine again.", ["2026-03-09"]),
    ]
    assert res.conversations == 1


def test_a_user_message_is_never_dropped_because_of_its_text(tmp_path):
    sid = "s"
    lines = [
        _event("user", sid, "2026-03-01T10:00:00Z", "Write the release notes."),
        _event("assistant", sid, "2026-03-01T10:00:30Z", ""),
        _event("user", sid, "2026-03-01T10:01:00Z", "Caveat: customers read these, so no jargon."),
        _event("user", sid, "2026-03-01T10:02:00Z", "[Request interrupted by user]"),
        _event(
            "user",
            sid,
            "2026-03-01T10:03:00Z",
            "<command-message>tidy</command-message>\n<command-name>/tidy</command-name>\n<command-args>Never use the word leverage</command-args>",
        ),  # fmt: skip
        json.dumps({"type": "user", "isMeta": True, "message": {"role": "user", "content": "meta line"}}),
    ]
    (tmp_path / "s.jsonl").write_text("\n".join(lines))
    got = texts(parsers.load_claude_code(tmp_path / "s.jsonl")[0])
    assert got == [
        "Write the release notes.",
        "Caveat: customers read these, so no jargon.",
        "[Request interrupted by user]",
        "Never use the word leverage",
    ]


# ---------------------------------------------------------------- consecutive messages and messages without a time


def test_consecutive_user_messages_are_not_merged_and_keep_their_own_dates():
    msgs = [
        ("human", "Draft a toast for the opening.", D(8, month=8)),
        ("human", "Make it under a minute to read out.", D(10, month=8)),
        ("assistant", "Here.", D(10, month=8)),
    ]
    got = {x.text: x.dates for x in harvest([chat("c", "t", msgs)], Config()).lines}
    assert got == {
        "Draft a toast for the opening.": ["2026-08-08"],
        "Make it under a minute to read out.": ["2026-08-10"],
    }


def test_a_message_without_a_time_sorts_after_the_message_before_it_and_says_estimated():
    msgs = [
        ("human", "Never say 'rustic'.", D(1)),
        ("assistant", "ok", D(1)),
        ("human", "'Rustic' is fine for the seconds range.", D(15, month=9)),
        ("assistant", "ok", D(15, month=9)),
        ("human", "Actually, never say 'rustic' at all.", None),
    ]
    res = harvest([chat("c", "t", msgs, created=D(1))], Config())
    assert [x.text for x in res.lines] == [
        "Never say 'rustic'.",
        "'Rustic' is fine for the seconds range.",
        "Actually, never say 'rustic' at all.",
    ]
    assert res.lines[-1].dates == ["2026-09-15 (estimated)"]


def test_since_keeps_a_message_without_a_time_when_a_neighbour_is_inside_the_window():
    msgs = [
        ("human", "Old.", D(1)),
        ("assistant", "ok", D(1)),
        ("human", "No time stamp on me.", None),
        ("assistant", "ok", D(20)),
    ]
    got = texts([chat("c", "t", msgs, created=D(1))], since=datetime(2026, 3, 10))
    assert got == ["No time stamp on me."]


# ---------------------------------------------------------------- nothing is dropped, the contract in one place


def test_harvest_has_no_filter_left():
    import tonebank.harvest as H

    assert not hasattr(H, "is_noise") and not hasattr(H, "NOISE_WORDS")


def test_the_same_sentence_said_twice_on_one_day_keeps_its_count_and_both_dates():
    msgs = [("human", "No emojis.", D(5, 9)), ("assistant", "ok", D(5, 9)), ("human", "No emojis.", D(5, 17))]
    res = harvest([chat("c", "t", msgs)], Config())
    assert res.lines[0].dates == ["2026-03-05", "2026-03-05"]
    text = cand.render([cand.item_from_line(x) for x in res.lines], res.stats(), [])
    assert "  - said 2 times: 2026-03-05, 2026-03-05" in text
    undated = [chat("t", "plain", [("human", "No emojis. No emojis.")], source="transcript")]
    res = harvest(undated, Config())
    assert res.lines[0].dates == ["", ""]
    assert "  - said 2 times: undated, undated" in cand.render([cand.item_from_line(x) for x in res.lines], {}, [])


# ---------------------------------------------------------------- redaction


def test_street_addresses_and_postcodes_are_redacted():
    assert redact("Returns go to 14 Example Street, ZZ1 1ZZ.") == "Returns go to [address], [postcode]."
    assert redact("Post to 7a Mill Lane and to 221 Example Road") == "Post to [address] and to [address]"
    assert redact("Our shop is at 3 Corner Close") == "Our shop is at [address]"
    assert redact("write to zz1 1zz") == "write to zz1 1zz"  # a postcode is matched in capitals only
    for keep in ("Use 3 short paragraphs close to the top", "Keep it to 2 sentences", "Under 40 words a post"):
        assert redact(keep) == keep


@pytest.mark.parametrize(
    "typed", ["Leontine", "Léontine", "LEONTINE", "lÉontine", "Anne Marie", "anne-marie", "Annemarie", "ANNE MARIE"]
)
def test_listed_names_are_matched_without_accents_hyphens_or_case(typed):
    out = redact(f"Copy in {typed} and tell them.", ["Léontine", "Anne-Marie"])
    assert out == "Copy in [name] and tell them." and typed not in out


def test_a_name_inside_another_word_is_left_alone():
    assert redact("Leontines are flowers", ["Léontine"]) == "Leontines are flowers"


@pytest.mark.parametrize(
    "rule",
    [
        "Write dates as 12.03.2026, never 03/12/2026.",
        "Use 1,500 not 1500 in prices.",
        "Line spacing 1.15 in the brochure.",
        "Round to 2.50 per unit",
        "Use 10 20 30 40 as the sizes",
        "Keep it to 5k words",
    ],
)
def test_number_and_date_format_rules_survive_redaction(rule):
    assert redact(rule) == rule


def test_money_with_a_currency_marker_is_still_redacted():
    assert redact("The fee is £1,500 or costs 20 pounds or $5k") == "The fee is [amount] or costs [amount] or [amount]"


def test_redaction_reaches_the_file_for_every_review_21_secret(tmp_path):
    convs, cfg = load("a")
    res = harvest(convs, cfg)
    text = cand.render([cand.item_from_line(x) for x in res.lines], res.stats(), cfg.scope_order())
    for secret in ("Wynfreda", "Quaile", "Vashti", "Example Street", "ZZ1 1ZZ", "07700", "01632", "mossbridle"):
        assert secret not in text, secret


# ---------------------------------------------------------------- scopes: every business gets one


def test_two_businesses_are_both_suggested_even_when_one_is_in_most_chats(tmp_path):
    convs = parsers.load_source(FIX / "a" / "export.zip")[0]  # claude.ai chats only: Ombrisk is in 15 of 24
    info: dict[str, str] = {}
    found = suggest_scopes(convs, info=info)
    assert sorted(k for f in found for k in f.keywords) == ["Halvenmoor", "Ombrisk"]
    assert "single" not in info or len(found) == 2
    assert [f.conversations for f in found] == sorted((f.conversations for f in found), reverse=True)
    assert found[0].keywords == ["Ombrisk"]  # the one in most chats comes first


def test_scopes_command_names_both_and_writes_both(tmp_path, capsys, monkeypatch):
    from tonebank.cli import main

    monkeypatch.chdir(tmp_path)
    cfg = tmp_path / "tonebank.toml"
    assert main(["scopes", str(FIX / "a" / "export.zip"), "--write"]) == 0
    said = capsys.readouterr().out
    assert "Ombrisk" in said and "Halvenmoor" in said
    written = cfg.read_text()
    assert "[scopes.ombrisk]" in written and "[scopes.halvenmoor]" in written
    assert main(["harvest", str(FIX / "a" / "export.zip"), "--config", str(cfg), "--out", str(tmp_path / "o")]) == 0
    said = capsys.readouterr().out
    assert "not needed" not in said


def test_merge_with_since_keeps_old_ticks_and_drops_old_unticked_lines(tmp_path, monkeypatch):
    """The guide tells the reader how --since and --merge work together; this is what it says."""
    from tonebank.cli import main

    src = tmp_path / "chats"
    src.mkdir()
    (src / "a.md").write_text("User: Never say bespoke.\nAssistant: ok\nUser: Write to the mill.\n", encoding="utf-8")
    out = tmp_path / "out"
    assert main(["harvest", str(src), "--out", str(out)]) == 0
    path = out / "candidates.md"
    text = path.read_text(encoding="utf-8").replace("- [ ] Never say bespoke.", "- [x] Never say bespoke.")
    path.write_text(text, encoding="utf-8")
    assert main(["harvest", str(src), "--out", str(out), "--merge"]) == 0
    again = path.read_text(encoding="utf-8")
    assert "- [x] Never say bespoke." in again and "Write to the mill." in again


def test_identical_sentences_in_two_files_without_ids_are_two_occurrences():
    a = chat("/x/a.md", "A", [("human", "Shorter.")], source="transcript")
    b = chat("/y/a.md", "A", [("human", "Shorter.")], source="transcript")
    lines = harvest([a, b], Config()).lines
    assert len(lines) == 1 and len(lines[0].dates) == 2


def test_the_same_message_read_twice_keeps_its_earliest_reading():
    late = Conversation("c1", "T", D(5), [Turn("human", "Shorter.", None, "u1")], "claude.ai")
    early = Conversation("c1", "T", D(5), [Turn("human", "Shorter.", D(3), "u1")], "claude.ai")
    (ln,) = harvest([late, early], Config()).lines
    assert ln.dates == ["2026-03-03"]
