from datetime import datetime, timezone

import pytest
from conftest import make_conv

from tonebank import candidates as cand
from tonebank import parsers
from tonebank.config import Config, parse_config
from tonebank.errors import UserError
from tonebank.harvest import harvest, parse_since
from tonebank.models import Candidate, Pair


def convs_from(data):
    return parsers.parse_claude_ai_data(data)[0]


def sample_data():
    out = []
    for i in range(3):
        out.append(
            make_conv(
                f"e{i}",
                f"Email {i}",
                [
                    ("human", f"Write an email to client {i} about the delivery email"),
                    (
                        "assistant",
                        "Dear Sir, I hope this finds you well. Here is a long and formal message for you today.",
                    ),
                    ("human", "Never open with 'I hope this finds you well'. Too long."),
                    ("assistant", "Hi. Here is the message."),
                ],
                created=f"2026-0{i + 1}-10T10:00:00Z",
            )
        )
    out.append(
        make_conv(
            "s1",
            "Insta",
            [
                ("human", "Write an Snapboard post caption for the bakery Crumb"),
                ("assistant", "NEW BREAD!!! #bread"),
                ("human", "No hashtags."),
                ("assistant", "New bread today."),
            ],
        )
    )
    return out


def test_harvest_end_to_end():
    cfg = parse_config({"scopes": {"bakery": {"keywords": ["Crumb"]}}})
    res = harvest(convs_from(sample_data()), cfg)
    assert res.conversations == 4 and res.corrections == 4
    by = {(c.scope, c.task): c for c in res.candidates}
    assert ("unscoped", "email") in by and ("bakery", "social") in by  # chats that match no scope: not "everywhere"
    top = [c for c in res.candidates if c.scope == "unscoped"]
    assert top[0].seen == 3
    assert res.stats()["conversations"] == 4


def test_since_and_scope_filters():
    cfg = parse_config({"scopes": {"bakery": {"keywords": ["Crumb"]}}})
    res = harvest(convs_from(sample_data()), cfg, since=parse_since("2026-02-01"))
    assert res.conversations == 3  # e1, e2 and the undated-by-export s1 (created 2026-03-01); e0 is January
    assert all(c.seen <= 2 for c in res.candidates)
    res = harvest(convs_from(sample_data()), cfg, scopes=["bakery"])
    assert res.conversations == 1 and res.skipped_scope == 3
    with pytest.raises(UserError, match="unknown scope"):
        harvest(convs_from(sample_data()), cfg, scopes=["nope"])


def test_since_excludes_undated():
    from tonebank.models import Conversation, Turn

    c = Conversation(
        "u", "t", None, [Turn("human", "x"), Turn("assistant", "y"), Turn("human", "Too long.")], "transcript"
    )
    res = harvest([c], Config(), since=datetime(2020, 1, 1, tzinfo=timezone.utc))
    assert res.conversations == 0 and res.skipped_undated == 1
    assert harvest([c], Config()).conversations == 1


def test_parse_since():
    assert parse_since("2026-01-02").month == 1
    with pytest.raises(UserError):
        parse_since("last week")


def test_min_seen_and_redaction():
    data = sample_data()
    data[0]["chat_messages"][2]["text"] = "Sign off with 'Cheers, Sam'. Mail sam@example.com."
    cfg = Config(redact_names=["Sam"])
    res = harvest(convs_from(data), cfg, min_seen=2)
    assert all(c.seen >= 2 for c in res.candidates)
    res = harvest(convs_from(data), cfg)
    text = " ".join(c.text for c in res.candidates)
    assert "Sign off with 'Cheers, [name]'." in text  # listed names are redacted in sign-offs too
    from tonebank.harvest import redact_rule

    assert redact_rule("Avoid being too formal with Sam.", ["Sam"]) == "Avoid being too formal with [name]."
    assert redact_rule("Sign off with 'Cheers, Sam'.", ["Sam"]) == "Sign off with 'Cheers, [name]'."
    assert redact_rule("Never use 'mail me at a@b.example.com'.", ["Sam"]) == "Never use 'mail me at [email]'."


def test_duplicate_conversation_ids_are_read_once():
    d = sample_data()
    res = harvest(convs_from(d + d), Config())
    assert res.conversations == 4


# ---- candidates.md round trip


def make_items():
    c = Candidate(
        "abcd1234",
        "bakery",
        "email",
        "Make it shorter.",
        3,
        4,
        [("Title one", "2026-01-01"), ("Title two", "")],
        [Pair("long", "short")],
    )
    d = Candidate("beefbeef", "everywhere", "general", "No emojis.", 1, 1, [("T", "2026-02-02")], [])
    return [cand.item_from_candidate(c, True), cand.item_from_candidate(d)]


def test_render_parse_round_trip():
    items = make_items()
    text = cand.render(items, {"conversations": 5}, ["bakery", "everywhere"])
    back, stats = cand.parse(text)
    assert stats == {"conversations": 5}
    assert [(i.scope, i.task, i.text, i.checked, i.id, i.seen, i.corrections) for i in back] == [
        ("bakery", "email", "Make it shorter.", True, "abcd1234", 3, 4),
        ("everywhere", "general", "No emojis.", False, "beefbeef", 1, 1),
    ]
    assert back[0].examples == [Pair("long", "short")]
    assert back[0].sources.startswith('"Title one" (2026-01-01); "Title two"')
    assert cand.render(back, {"conversations": 5}, ["bakery", "everywhere"]) == text


def test_sources_truncated():
    c = Candidate("abcd1234", "s", "email", "Rule x.", 7, 7, [(f"T{i}", "") for i in range(7)], [])
    assert "+2 more" in cand.item_from_candidate(c).sources


def test_parse_ignores_items_outside_headings_and_keeps_hand_written():
    text = "- [x] stray\n## Scope: a\n\n### Task: email\n\n- [x] Hand written rule\n  - note: keep me\n- [X] Upper X\n"
    items, _ = cand.parse(text)
    assert [(i.text, i.checked, i.id) for i in items] == [("Hand written rule", True, None), ("Upper X", True, None)]
    assert items[0].extra == ["  - note: keep me"]


def test_merge_keeps_ticks_and_edits_and_user_rules():
    old = cand.parse(cand.render(make_items(), {}, []))[0]
    old[0].text = "Keep it brief and plain."  # user edited wording (same id)
    old[1].checked = False
    old.append(cand.Item("bakery", "email", "My own rule here.", True))
    old.append(cand.Item("bakery", "email", "Old unticked.", False, "11111111"))
    new = [
        cand.item_from_candidate(Candidate("abcd1234", "bakery", "email", "Make it shorter.", 5, 6, [("T", "")], [])),
        cand.item_from_candidate(Candidate("22222222", "bakery", "email", "Brand new rule.", 1, 1, [("N", "")], [])),
    ]
    merged, matched, kept = cand.merge(old, new, 0.5)
    texts = {i.text: i for i in merged}
    assert matched == 1 and kept == 1
    assert texts["Keep it brief and plain."].checked and texts["Keep it brief and plain."].seen == 5
    assert "Brand new rule." in texts and not texts["Brand new rule."].checked
    assert "My own rule here." in texts
    assert "Old unticked." not in texts
    assert "No emojis." not in texts  # unticked, with an id, and no longer seen -> dropped
    assert texts["Keep it brief and plain."].examples == [Pair("long", "short")]  # user's examples preserved


def test_merge_matches_by_wording_when_id_changed():
    old = [cand.Item("a", "email", "Make it shorter.", True, "00000000", 2)]
    new = [cand.item_from_candidate(Candidate("99999999", "a", "email", "Keep it brief.", 4, 4, [("T", "")], []))]
    merged, matched, _ = cand.merge(old, new, 0.5)
    assert matched == 1 and merged[0].checked and merged[0].text == "Make it shorter."
    other_scope = [cand.Item("b", "email", "Make it shorter.", True, "00000000", 2)]
    merged, matched, _ = cand.merge(other_scope, new, 0.5)
    assert matched == 0


def test_stray_html_comments_are_not_rule_text():
    text = "## Scope: a\n\n### Task: email\n\n- [x] Keep it plain. <!-- id:zzzz --> <!-- note -->\n"
    items, _ = cand.parse(text)
    assert items[0].text == "Keep it plain." and items[0].id is None
