"""The guarantees of harvest: every sentence you wrote is listed, exactly, in order, with its date, in its own scope,
redacted, with a stable id. Checked on the reviewers' invented data and on built chats."""

import json
import random
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import lossless_lib as L
import pytest

from tonebank import candidates as cand
from tonebank import parsers
from tonebank.config import Config, load_config, parse_config
from tonebank.harvest import harvest, is_noise, line_id, sentence_spans
from tonebank.models import Conversation, Turn

FIX = Path(__file__).parent / "fixtures"
NAMES = {"review19": ["Jory", "Petroc", "Kensa"], "review20": ["Corvin", "Isaura", "Delphine"]}


def load(fix: str, name: str):
    d = FIX / fix
    cfg = load_config(d / name / "tonebank.toml")
    if name == "a":
        convs = parsers.load_source(d / "a" / "export.zip")[0] + parsers.load_claude_code(d / "a/claude/projects")[0]
    elif name == "c":
        convs = parsers.load_source(d / "c" / "transcripts")[0]
    else:
        convs = parsers.load_source(d / name / "export.zip")[0]
    return convs, cfg


def render(convs, cfg, **kw):
    res = harvest(convs, cfg, **kw)
    return cand.render([cand.item_from_line(x) for x in res.lines], res.stats(), cfg.scope_order()), res


# ---------------------------------------------------------------- the reviewers' data


@pytest.mark.parametrize("fix", ["review19", "review20"])
@pytest.mark.parametrize("name", ["a", "b", "c"])
def test_every_statement_the_reviews_counted_is_listed(fix, name):
    convs, cfg = load(fix, name)
    text, _ = render(convs, cfg)
    s = L.score(FIX / fix, [name], text, NAMES[fix])
    assert s["truth"] > 0
    assert s["lost"] == [] and s["leaks"] == []
    assert s["nonexact"] == [] and s["date_bad"] == [] and s["order_bad"] == []


def test_the_review_20_totals():
    total = 0
    for name in "abc":
        convs, cfg = load("review20", name)
        text, _ = render(convs, cfg)
        s = L.score(FIX / "review20", [name], text, NAMES["review20"])
        total += s["truth"]
        assert s["lost"] == []
    assert total == 133  # the statements review 20 counted as rules


@pytest.mark.parametrize("fix", ["review20"])
def test_the_non_rule_sentences_are_listed_too_unless_they_are_greetings_or_thanks(fix):
    truth = [t for t in json.loads((FIX / fix / "truth.json").read_text()) if t.get("kind") == "N"]
    assert len(truth) == 117
    by_set = {}
    for name in "abc":
        convs, cfg = load(fix, name)
        text, _ = render(convs, cfg)
        by_set[name] = L.parse_lines(text)
    L.NAMES[:] = NAMES[fix]
    missing = [
        t["anchor"] for t in truth if not L.anchor_kept(t["anchor"], by_set[t["set"]]) and not is_noise(t["anchor"])
    ]
    assert missing == []


def test_lost_counts_are_independent_of_the_noise_rule():
    convs, cfg = load("review20", "b")
    text, res = render(convs, cfg, keep_all=True)
    assert res.noise == 0
    s = L.score(FIX / "review20", ["b"], text, NAMES["review20"])
    assert s["lost"] == []


# ---------------------------------------------------------------- built chats


def D(day, hh=10, mm=0, tz=timezone.utc):
    return datetime(2026, 3, day, hh, mm, tzinfo=tz)


def chat(cid, title, msgs, created=None, source="claude.ai"):
    """msgs: list of (role, text, ts or None)"""
    return Conversation(cid, title, created, [Turn(r, t, ts) for r, t, ts in msgs], source)


def lines_of(convs, cfg=None, **kw):
    return harvest(convs, cfg or Config(), **kw).lines


def test_every_sentence_of_every_message_is_listed_in_order():
    msgs = [
        ("human", "Write a note about the harvest fair. Keep it warm! Is that clear?\nAlso, no jargon", D(1)),
        ("assistant", "Draft.", D(1)),
        ("human", "1. Shorter\n2. Plainer. 3. Fewer adjectives e.g. lovely, lovely.", D(2)),
        ("assistant", "Draft 2.", D(2)),
        ("human", "Mr. Hale reads these. Use British spelling.", D(3)),
    ]
    got = lines_of([chat("c1", "t", msgs)])
    texts = [x.text for x in got]
    assert texts == [
        "Write a note about the harvest fair.",
        "Keep it warm!",
        "Is that clear?",
        "Also, no jargon",
        "1. Shorter",
        "2. Plainer.",
        "3. Fewer adjectives e.g. lovely, lovely.",
        "Mr. Hale reads these.",
        "Use British spelling.",
    ]


def test_sentence_spans_cover_every_character_that_is_not_white_space():
    rnd = random.Random(7)
    bits = [
        "Hello.",
        "no",
        "1.",
        "e.g.",
        "Mr.",
        "Wait!",
        "why?",
        "\n",
        "  ",
        "\t",
        "café",
        "x y",
        "-",
        "*",
        "3.5",
        "okay",
    ]
    for _ in range(400):
        raw = " ".join(rnd.choice(bits) + rnd.choice(["", " ", "\n", "\n\n"]) for _ in range(rnd.randint(1, 12)))
        spans = sentence_spans(raw)
        assert all(a < b for a, b in spans) and spans == sorted(spans)
        assert all(spans[i][1] <= spans[i + 1][0] for i in range(len(spans) - 1))
        covered = "".join(raw[a:b] for a, b in spans)
        assert "".join(raw.split()) == "".join(covered.split())


def test_quotes_are_exact_slices_of_what_was_written():
    raw = "Please   keep it\tshort.  Never say   'bespoke'.\nLine two: ok?"
    got = lines_of([chat("c", "t", [("human", raw, D(1))])])
    assert [x.text for x in got] == ["Please keep it short.", "Never say 'bespoke'.", "Line two: ok?"]
    for x in got:
        assert " ".join(x.text.split()) in " ".join(raw.split())


def test_nothing_is_dropped_by_rule_likeness():
    msgs = [("human", "The sky is blue. My cat sleeps a lot. Fish.", D(1))]
    assert [x.text for x in lines_of([chat("c", "t", msgs)])] == ["The sky is blue.", "My cat sleeps a lot.", "Fish."]


def test_very_long_sentences_are_kept_whole_and_still_redacted():
    cfg = parse_config({"redact_names": ["Wyndham Pryce"]})
    long = ("word " * 3000) + "Wyndham Pryce " + ("word " * 3000)
    got = lines_of([chat("c", "t", [("human", long, D(1))])], cfg)
    assert (
        len(got) == 1 and len(got[0].text.split()) == 6001 and "Wyndham" not in got[0].text and "[name]" in got[0].text
    )
    split_name = ("a " * 4000) + "Wyndham Pryce"  # a name across a chunk boundary
    for pad in range(0, 40):
        raw = ("b" * pad + " ") + ("x " * 3990) + "Wyndham Pryce" + " tail"
        t = lines_of([chat("c", "t", [("human", raw, D(1))])], cfg)[0].text
        assert "Wyndham" not in t and "Pryce" not in t, pad
    assert split_name


# ---------------------------------------------------------------- noise: the listed, fail-open rule


@pytest.mark.parametrize(
    "s",
    [
        "Hi!",
        "Hello there.",
        "Thanks!",
        "Thank you so much!",
        "Thanks a lot.",
        "Great, thanks!",
        "Perfect.",
        "...",
        "\U0001f642",
        "Cheers",
        "Hi Claude,",
    ],
)
def test_greetings_thanks_and_praise_are_dropped(s):
    assert is_noise(s)


@pytest.mark.parametrize(
    "s",
    [
        "Yes.",
        "No.",
        "Sure.",
        "OK.",
        "Fine.",
        "Good.",
        "Thanks, keep it under 50 words.",
        "Hi, no jargon please.",
        "Shorter!",
        "Great, but shorter.",
        "Yep",
        "1.",
        "2026",
    ],
)
def test_anything_uncertain_stays(s):
    # "1." and "2026" are not noise: they hold a digit
    assert not is_noise(s)


def test_noise_is_counted_and_keep_all_turns_it_off():
    msgs = [("human", "Hi! Write a note.", D(1)), ("assistant", "x", D(1)), ("human", "Thanks!", D(1))]
    res = harvest([chat("c", "t", msgs)], Config())
    assert [x.text for x in res.lines] == ["Write a note."] and res.noise == 2 and res.sentences == 3
    res = harvest([chat("c", "t", msgs)], Config(), keep_all=True)
    assert [x.text for x in res.lines] == ["Hi!", "Write a note.", "Thanks!"] and res.noise == 0


# ---------------------------------------------------------------- dates and order


def test_dates_are_the_utc_day_of_each_message_even_in_a_long_chat():
    est = timezone(timedelta(hours=-5))
    msgs = [
        ("human", "First day.", D(1, 23, 30, est)),  # 04:30 UTC on the 2nd
        ("assistant", "ok", D(2)),
        ("human", "Weeks later.", D(20, 0, 15, timezone(timedelta(hours=2)))),  # 22:15 UTC on the 19th
        ("assistant", "ok", D(20)),
        ("human", "Same day, no stamp.", None),
    ]
    got = {x.text: x for x in lines_of([chat("c", "t", msgs, created=D(1, 9))])}
    assert got["First day."].dates == ["2026-03-02"]
    assert got["Weeks later."].dates == ["2026-03-19"]
    assert got["Same day, no stamp."].dates == ["2026-03-01 (chat date)"]


def test_order_is_by_message_time_not_by_input_order_or_chat_start():
    a = chat("a", "Old chat, new message", [("human", "Written late.", D(25))], created=D(1))
    b = chat("b", "Newer chat", [("human", "Written middle.", D(10))], created=D(9))
    c = chat("c", "Middle", [("human", "Written first.", D(2))], created=D(8))
    for order in ([a, b, c], [c, b, a], [b, a, c]):
        assert [x.text for x in lines_of(order)] == ["Written first.", "Written middle.", "Written late."]


def test_undated_sentences_come_last_in_the_order_they_were_read_and_have_no_date():
    dated = chat("d", "dated", [("human", "Dated one.", D(5))])
    t1 = chat("t1", "plain 1", [("human", "Undated one. Undated two.", None)], source="transcript")
    t2 = chat("t2", "plain 2", [("human", "Undated three.", None)], source="transcript")
    res = harvest([t1, dated, t2], Config())
    assert [x.text for x in res.lines] == ["Dated one.", "Undated one.", "Undated two.", "Undated three."]
    text = cand.render([cand.item_from_line(x) for x in res.lines], res.stats(), [])
    block = text.split("- [ ] Undated one.")[1].split("- [ ]")[0]
    assert "date:" not in block and 'chat: "plain 1"' in block


def test_shuffled_input_gives_the_same_file_byte_for_byte():
    convs, cfg = load("review20", "b")
    base, _ = render(convs, cfg)
    for seed in range(5):
        shuffled = list(convs)
        random.Random(seed).shuffle(shuffled)
        again, _ = render(shuffled, cfg)
        assert again == base


def test_two_runs_give_the_same_file():
    convs, cfg = load("review20", "a")
    assert render(convs, cfg)[0] == render(convs, cfg)[0]


# ---------------------------------------------------------------- duplicates


def test_identical_sentences_share_one_line_with_a_count_and_every_date_placed_at_the_last_time():
    a = chat("a", "Chat A", [("human", "Never say 'bespoke'.", D(1))])
    b = chat("b", "Chat B", [("human", "Never say 'bespoke'. Keep it short.", D(9))])
    c = chat("c", "Chat C", [("human", "Never say 'bespoke'.", D(20))])
    mid = chat("m", "Mid", [("human", "Make it warm.", D(12))])
    res = harvest([a, b, c, mid], Config())
    assert [x.text for x in res.lines] == ["Keep it short.", "Make it warm.", "Never say 'bespoke'."]
    line = res.lines[-1]
    assert line.dates == ["2026-03-01", "2026-03-09", "2026-03-20"] and line.chats == ["Chat A", "Chat B", "Chat C"]
    text = cand.render([cand.item_from_line(x) for x in res.lines], res.stats(), [])
    assert "  - said 3 times: 2026-03-01, 2026-03-09, 2026-03-20" in text
    assert res.sentences == 5 and len(res.lines) == 3


def test_only_exact_duplicates_are_collapsed():
    msgs = [("human", "Keep it short. keep it short. Keep it  short! Keep it short.", D(1))]
    got = lines_of([chat("c", "t", msgs)])
    assert [(x.text, len(x.dates)) for x in got] == [
        ("keep it short.", 1),
        ("Keep it short!", 1),
        ("Keep it short.", 2),
    ]


def test_the_same_sentence_in_two_scopes_is_two_lines():
    cfg = parse_config({"scopes": {"bakery": {"keywords": ["Crumb"]}, "bikes": {"keywords": ["Spoke"]}}})
    a = chat("a", "Crumb loaves", [("human", "Crumb loaves. Never say hi.", D(1))])
    b = chat("b", "Spoke repairs", [("human", "Spoke repairs. Never say hi.", D(2))])
    got = lines_of([a, b], cfg)
    assert sorted((x.scope, x.text) for x in got).count(("bakery", "Never say hi.")) == 1
    assert len([x for x in got if x.text == "Never say hi."]) == 2


# ---------------------------------------------------------------- scopes never leak


def test_no_sentence_crosses_into_another_scope():
    cfg = parse_config({"scopes": {"bakery": {"keywords": ["Crumb"]}, "bikes": {"keywords": ["Spoke"]}}})
    convs = []
    for i in range(6):
        convs.append(chat(f"b{i}", f"Crumb note {i}", [("human", f"Crumb order {i}. Bakery-only-{i}.", D(i + 1))]))
        convs.append(chat(f"k{i}", f"Spoke note {i}", [("human", f"Spoke order {i}. Bike-only-{i}.", D(i + 1))]))
    convs.append(chat("x", "Something else", [("human", "Tarnholt-only.", D(3))]))
    got = lines_of(convs, cfg)
    for x in got:
        if x.text.startswith("Bakery-only"):
            assert x.scope == "bakery"
        if x.text.startswith("Bike-only"):
            assert x.scope == "bikes"
        if x.text.startswith("Tarnholt"):
            assert x.scope == "unscoped"
    assert len(got) == 25
    only = lines_of(convs, cfg, scopes=["bikes"])
    assert {x.scope for x in only} == {"bikes"} and len(only) == 12


def test_the_reviewers_scoped_data_has_no_leak_in_the_file():
    convs, cfg = load("review20", "a")
    _, res = render(convs, cfg)
    chats = {}
    for c in convs:
        for t in c.turns:
            chats.setdefault(c.title, set()).add(t.text)
    for x in res.lines:
        for title in x.chats:
            assert any(x.text.split("[")[0].strip()[:20] in t for t in chats[title]) or "[" in x.text


# ---------------------------------------------------------------- redaction


def test_nothing_redacted_reaches_the_file_or_the_skill(tmp_path):
    cfg = parse_config({"redact_names": ["Perpetua Vane"], "scopes": {"shop": {"keywords": ["Lanternmoth"]}}})
    raw = (
        "Email Perpetua Vane at perpetua@mail.example.com or ring 07700 900123. Visit https://lanternmoth.example.com/x. "
        "It costs £1,250 for Lanternmoth."
    )
    conv = chat("c", "Note for Perpetua Vane", [("human", raw, D(1))])
    text, _ = render([conv], cfg)
    for secret in ("Perpetua", "Vane", "perpetua@", "07700", "900123", "https://", "1,250"):
        assert secret not in text, secret
    assert "[name]" in text and "[email]" in text and "[phone]" in text
    items = cand.parse(text)[0]
    for it in items:
        it.checked = True
    from tonebank.build import build

    build(items, cfg, tmp_path, tmp_path / "skills", today="2026-01-01")
    for p in tmp_path.rglob("*"):
        if p.is_file() and p.suffix in (".md", ".json"):
            body = p.read_text()
            assert "Perpetua" not in body and "07700" not in body and "perpetua@" not in body, p


# ---------------------------------------------------------------- ids


def test_ids_depend_on_scope_and_sentence_only():
    a = chat("a", "A", [("human", "Never say 'bespoke'. Keep it short.", D(1))])
    b = chat("b", "B", [("human", "Something else entirely.", D(2))])
    ids = {x.text: x.id for x in lines_of([a])}
    both = {x.text: x.id for x in lines_of([b, a])}
    assert all(both[t] == i for t, i in ids.items())
    assert all(re.fullmatch(r"[0-9a-f]{8}", i) for i in both.values()) and len(set(both.values())) == len(both)
    moved = chat("a2", "other title", [("human", "Never say 'bespoke'.", D(9))])
    assert {x.text: x.id for x in lines_of([moved])}["Never say 'bespoke'."] == ids["Never say 'bespoke'."]


def test_ids_are_stable_over_reviewers_data_and_unique_per_scope():
    convs, cfg = load("review20", "a")
    r1 = harvest(convs, cfg).lines
    r2 = harvest(list(reversed(convs)), cfg).lines
    assert {(x.scope, x.text): x.id for x in r1} == {(x.scope, x.text): x.id for x in r2}
    assert len({(x.scope, x.id) for x in r1}) == len(r1)


def test_an_id_clash_is_resolved_the_same_way_every_time():
    first = line_id("s", "a")
    second = line_id("s", "b", {first})
    assert first != second and line_id("s", "b", {first}) == second
    assert line_id("s", "a") == first  # not affected by anything else


# ---------------------------------------------------------------- --since and merge


def test_since_keeps_only_sentences_written_on_or_after_the_day():
    msgs = [("human", "Old words.", D(1)), ("assistant", "x", D(1)), ("human", "New words.", D(20))]
    res = harvest([chat("c", "t", msgs, created=D(1))], Config(), since=datetime(2026, 3, 10))
    assert [x.text for x in res.lines] == ["New words."]
    res = harvest([chat("c", "t", msgs[:1], created=D(1))], Config(), since=datetime(2026, 3, 10))
    assert res.lines == [] and res.conversations == 0
    undated = chat("u", "u", [("human", "No date.", None)], source="transcript")
    res = harvest([undated], Config(), since=datetime(2026, 1, 1))
    assert res.lines == [] and res.skipped_undated == 1


def test_merge_keeps_ticks_rewording_and_writing_by_id():
    convs, cfg = load("review20", "b")
    first = [cand.item_from_line(x) for x in harvest(convs, cfg).lines]
    first[3].checked = True
    first[3].text = "A reworded rule."
    first[3].writing = "email"
    again = [cand.item_from_line(x) for x in harvest(convs, cfg).lines]
    merged, matched, kept = cand.merge(cand.parse(cand.render(first, {}, []))[0], again)
    assert matched == len(again) and kept == 0
    assert merged[3].checked and merged[3].text == "A reworded rule." and merged[3].writing == "email"
    assert sum(m.checked for m in merged) == 1


def test_render_and_parse_round_trip():
    convs, cfg = load("review20", "a")
    items = [cand.item_from_line(x) for x in harvest(convs, cfg).lines]
    items[0].checked = True
    text = cand.render(items, {"lines": len(items)}, cfg.scope_order())
    back, stats = cand.parse(text)
    assert stats == {"lines": len(items)}
    assert [(i.scope, i.text, i.id, i.dates, i.chats, i.checked) for i in back] == [
        (i.scope, i.text, i.id, [d for d in i.dates] if len(i.dates) != 1 or i.dates[0] else [], i.chats, i.checked)
        for i in items
    ]


def test_the_same_sentence_in_two_scopes_has_two_ids():
    cfg = parse_config({"scopes": {"bakery": {"keywords": ["Crumb"]}, "bikes": {"keywords": ["Spoke"]}}})
    a = chat("a", "Crumb loaves", [("human", "Crumb loaves. Never say hi.", D(1))])
    b = chat("b", "Spoke repairs", [("human", "Spoke repairs. Never say hi.", D(2))])
    ids = [x.id for x in lines_of([a, b], cfg) if x.text == "Never say hi."]
    assert len(ids) == 2 and ids[0] != ids[1]


def test_since_includes_a_message_written_exactly_at_the_start_of_the_day():
    msgs = [("human", "On the dot.", D(10, 0, 0)), ("human", "A minute before.", D(9, 23, 59))]
    res = harvest([chat("c", "t", msgs)], Config(), since=datetime(2026, 3, 10))
    assert [x.text for x in res.lines] == ["On the dot."]


def test_messages_at_the_same_second_are_ordered_by_chat_id_not_by_input_order():
    a = chat("b-chat", "B", [("human", "From chat b.", D(5))])
    b = chat("a-chat", "A", [("human", "From chat a.", D(5))])
    assert [x.text for x in lines_of([a, b])] == ["From chat a.", "From chat b."]
    assert [x.text for x in lines_of([b, a])] == ["From chat a.", "From chat b."]
