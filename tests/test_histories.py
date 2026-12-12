"""The guarantees of a harvest, measured: every rule-like statement lands in the history of its topic (nothing lost),
in time order, with the user's exact words, under the right scope and topic. tonebank does not judge which statement
is current, so none of these tests ask for that."""

import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "fixtures"))

import evolving_make as evo  # noqa: E402
import histories_lib as L  # noqa: E402
import review18_truth as truth  # noqa: E402

from tonebank import candidates as cand  # noqa: E402
from tonebank import parsers  # noqa: E402
from tonebank.config import Config, parse_config  # noqa: E402
from tonebank.harvest import harvest  # noqa: E402
from tonebank.models import Conversation, Turn  # noqa: E402


def _cfg(scopes):
    return parse_config({"scopes": {k: {"keywords": v} for k, v in scopes.items()}}) if scopes else Config()


@pytest.fixture(scope="module")
def sets():
    out = {}
    for name in "abcd":
        convs = L.r18_convs(name)
        cfg = _cfg(truth.SCOPES_A if name == "a" else None)
        out[name] = (convs, cfg, harvest(convs, cfg))
    convs = parsers.parse_claude_ai_data(evo.conversations())[0]
    cfg = _cfg(evo.SCOPES)
    out["e"] = (convs, cfg, harvest(convs, cfg))
    return out


# ---------------------------------------------------------------- recall and precision of topic assignment


def test_evolving_user_every_statement_lands_in_its_topic(sets):
    _, _, res = sets["b"]
    m = L.measure(res.statements, truth.parse(truth.STATEMENTS_B), L.r18_ids("b"))
    assert m["missing"] == [] and m["misfiled"] == [] and m["recall"] == 1.0
    assert m["precision"] >= 0.98, m["spurious"] + m["wrong_topic"]
    assert len(m["spurious"]) <= 1 and m["wrong_topic"] == []


def test_scoped_businesses_statements_land_in_topic_and_scope(sets):
    convs, _, res = sets["a"]
    ids = L.r18_ids("a")
    inv = {v: k for k, v in ids.items()}
    mine = [s for s in res.statements if s.conv_id in inv]
    m = L.measure(mine, truth.parse(truth.STATEMENTS_A), ids)
    assert m["missing"] == [] and m["misfiled"] == [] and m["recall"] == 1.0
    assert m["precision"] >= 0.97, m["spurious"] + m["wrong_topic"]
    for s in mine:  # a statement never leaks into another business
        assert s.scope == truth.SCOPE_OF_PREFIX_A.get(inv[s.conv_id][0], "unscoped"), (inv[s.conv_id], s.scope)


def test_invented_evolving_cases_every_statement_lands_in_its_topic(sets):
    _, _, res = sets["e"]
    rows, ids = [], {}
    for case in evo.CASES.values():
        rows += case["statements"]
    for code, *_ in rows:
        ids[code] = f"evo-{code}"
    m = L.measure(res.statements, rows, ids)
    assert m["missing"] == [] and m["misfiled"] == [] and m["recall"] == 1.0
    assert m["precision"] >= 0.98, m["spurious"] + m["wrong_topic"]


# ---------------------------------------------------------------- invariants on every fixture set


@pytest.mark.parametrize("name", list("abcde"))
def test_nothing_is_lost_between_harvest_and_candidates_md(sets, name):
    _, cfg, res = sets[name]
    items = [cand.item_from_statement(s) for s in res.statements]
    text = cand.render(items, res.stats(), cfg.scope_order())
    back, _ = cand.parse(text)
    assert [i.id for i in back] == [s.id for s in res.statements]
    assert [(i.scope, i.topic, i.date, i.chat, i.quote, i.text) for i in back] == [
        (s.scope, s.topic, s.date, s.title, s.quote, s.rule) for s in res.statements
    ]
    assert len({s.id for s in res.statements}) == len(res.statements)


@pytest.mark.parametrize("name", list("abcde"))
def test_every_topic_history_is_in_time_order(sets, name):
    _, _, res = sets[name]
    seen = {}
    for s in res.statements:
        seen.setdefault((s.scope, s.topic), []).append(s)
    for key, hist in seen.items():
        dated = [s.date for s in hist if s.date]
        assert dated == sorted(dated), key
        assert [s.when for s in hist] == sorted(s.when for s in hist), key
        assert all(s.date for s in hist[: len(dated)])  # undated statements come last


@pytest.mark.parametrize("name", list("abcde"))
def test_quotes_are_the_users_exact_words(sets, name):
    convs, _, res = sets[name]
    by_id = {c.id: c for c in convs}
    for s in res.statements:
        human = [t.text for t in by_id[s.conv_id].turns if t.role == "human"]
        assert any(s.quote in t for t in human), (s.quote, s.rule)
        assert s.quote == s.quote.strip() and s.quote


@pytest.mark.parametrize("name", list("abde"))
def test_the_order_of_the_input_changes_nothing(sets, name):
    convs, cfg, res = sets[name]
    shuffled = list(convs)
    random.Random(7).shuffle(shuffled)
    again = harvest(shuffled, cfg)
    assert [(s.scope, s.topic, s.rule, s.quote, s.date, s.id) for s in again.statements] == [
        (s.scope, s.topic, s.rule, s.quote, s.date, s.id) for s in res.statements
    ]


@pytest.mark.parametrize("name", list("abcde"))
def test_a_statement_is_filed_under_the_topic_its_rule_names(sets, name):
    """A rule read from a sentence is filed under the topic of that rule, never under another topic."""
    from tonebank.topics import topic_of_rule

    _, _, res = sets[name]
    for s in res.statements:
        if s.kind == "rule" and s.topic not in ("tone and wording", "unsorted"):
            got = topic_of_rule(s.rule)
            assert L.norm_topic(got) == L.norm_topic(s.topic) or got == "tone and wording", (s.rule, s.topic, got)


def test_two_chats_in_different_scopes_never_share_a_history():
    def conv(cid, title, date, fix):
        return Conversation(
            cid,
            title,
            parsers.parse_ts(date),
            [Turn("human", f"Write a reply for {title}."), Turn("assistant", "Dear Sir, hello."), Turn("human", fix)],
            "claude.ai",
        )

    cfg = _cfg({"red": ["Redshop"], "blue": ["Blueshop"]})
    res = harvest(
        [
            conv("1", "Redshop reply", "2026-01-01T10:00:00Z", "No emojis."),
            conv("2", "Blueshop reply", "2026-01-02T10:00:00Z", "At most 2 emojis."),
        ],
        cfg,
    )
    assert {(s.scope, s.rule) for s in res.statements} == {("red", "No emojis."), ("blue", "Use at most 2 emojis.")}


def test_a_changed_rule_is_listed_in_order_and_nothing_is_dropped_or_merged():
    def conv(n, date, fix):
        return Conversation(
            f"c{n}",
            f"Quote {n} for Ashby Ltd",
            parsers.parse_ts(date),
            [Turn("human", "Write a reply for Ashby Ltd."), Turn("assistant", "Dear Sir, hello."), Turn("human", fix)],
            "claude.ai",
        )

    convs = [
        conv(3, "2026-03-01T10:00:00Z", "Never use 'splendid'."),
        conv(1, "2026-01-01T10:00:00Z", "Never use 'splendid'."),
        conv(2, "2026-02-01T10:00:00Z", "Never say splendid again."),
        conv(4, "2026-04-01T10:00:00Z", "You can use 'splendid' again."),
    ]
    res = harvest(convs, Config())
    hist = [s for s in res.statements if s.topic.startswith("phrase")]
    assert [s.date for s in hist] == ["2026-01-01", "2026-02-01", "2026-03-01", "2026-04-01"]
    assert [s.quote for s in hist] == [
        "Never use 'splendid'.",
        "Never say splendid again.",
        "Never use 'splendid'.",
        "You can use 'splendid' again.",
    ]
    assert len({s.topic for s in hist}) == 1
    assert not any(s.checked for s in hist)  # a topic that changed is never pre-ticked


def test_a_topic_with_one_rule_said_twice_is_pre_ticked_and_a_changed_one_is_not(sets):
    _, _, res = sets["e"]
    by_topic = {}
    for s in res.statements:
        by_topic.setdefault((s.scope, s.topic), []).append(s)
    assert all(s.checked for s in by_topic[("dunsmoor", "sign-off")])  # E18: one rule, two chats
    for scope, topic in (("quillowick", "greeting"), ("tansyfold", "length"), ("brindlecombe", "phrase 'scrumptious'")):
        assert not any(s.checked for s in by_topic[(scope, topic)]), (scope, topic)


def _chat(cid, date, fix, ask="Write a reply for Ashby Ltd.", draft="Dear Sir, hello."):
    return Conversation(
        cid,
        f"Reply {cid} for Ashby Ltd",
        parsers.parse_ts(date) if date else None,
        [Turn("human", ask), Turn("assistant", draft), Turn("human", fix)],
        "claude.ai",
    )


def test_undated_chats_come_after_every_dated_one_in_a_history():
    res = harvest(
        [
            _chat("u", None, "Sign off with 'Cheers, Tom'."),
            _chat("b", "2026-05-01T10:00:00Z", "Sign off with 'Best, Tom'."),
            _chat("a", "2026-01-01T10:00:00Z", "Sign off with 'Regards, Tom'."),
        ],
        Config(),
    )
    hist = [s for s in res.statements if s.topic == "sign-off"]
    assert [s.conv_id for s in hist] == ["a", "b", "u"] and hist[-1].date == ""


def test_a_quote_is_only_the_part_of_the_message_that_states_the_rule():
    fix = "Thanks for the draft. The weather here is grim. Never use 'splendid'. I will be away on Monday."
    res = harvest([_chat("q", "2026-01-01T10:00:00Z", fix)], Config())
    (st,) = [s for s in res.statements if s.topic.startswith("phrase")]
    assert st.quote == "Never use 'splendid'." and st.quote in fix


def test_a_topic_history_is_filed_by_a_phrase_only_the_same_scope_knows():
    cfg = _cfg({"red": ["Redshop"], "blue": ["Blueshop"]})

    def conv(cid, title, date, fix):
        return Conversation(
            cid,
            title,
            parsers.parse_ts(date),
            [
                Turn("human", f"Write a reply for {title}."),
                Turn("assistant", "A velvety, cosy hello."),
                Turn("human", fix),
            ],
            "claude.ai",
        )

    res = harvest(
        [
            conv("1", "Redshop reply", "2026-01-01T10:00:00Z", "Never use 'velvety'."),
            conv(
                "2",
                "Blueshop reply",
                "2026-02-01T10:00:00Z",
                "Velvety was a bad word for me. You can say it again now.",
            ),
        ],
        cfg,
    )
    blue = [s for s in res.statements if s.scope == "blue"]
    assert all("velvety" not in s.topic for s in blue), [(s.topic, s.rule) for s in blue]


def test_topics_are_listed_in_a_fixed_order_with_unsorted_last():
    from tonebank.topics import order_of

    labels = ["unsorted", "tone and wording", "phrase 'zed'", "phrase 'abc'", "formatting", "greeting", "length"]
    ordered = sorted(labels, key=order_of)
    assert ordered[0] == "greeting" and ordered[-1] == "unsorted"
    assert ordered.index("phrase 'abc'") < ordered.index("phrase 'zed'") < ordered.index("tone and wording")
    assert ordered.index("length") < ordered.index("phrase 'abc'")


def test_kind_labels_describe_the_wording_of_a_sentence_without_a_rule_shape():
    from tonebank.releases import mention_kind

    assert mention_kind("Never use 'scrumptious' again, I was wrong to relax.") == "ban"
    assert mention_kind("Stop saying it.") == "ban"
    assert mention_kind("I've made my peace with 'scrumptious', use it if it fits.") == "release"
    assert mention_kind("About the exclamation marks. Use them when they fit.") == "release"
    assert mention_kind("Hashtags are your call now.") == "release"
    assert mention_kind("Emojis are still fine.") == "mention"


def _kinds(*fixes):
    convs = [_chat(f"k{n}", f"2026-0{n + 1}-01T10:00:00Z", fix) for n, fix in enumerate(fixes)]
    return {s.quote: s.kind for s in harvest(convs, Config()).statements}


def test_a_ban_a_release_and_a_lifted_limit_are_labelled_in_candidates_md():
    first = "Never use 'scrumptious'."
    ks = _kinds(
        first,
        "I've made my peace with scrumptious, use it if it fits.",
        "Never use 'scrumptious' again, I was wrong to relax.",
    )
    assert ks["I've made my peace with scrumptious, use it if it fits."] == "release"
    assert ks["Never use 'scrumptious' again, I was wrong to relax."] == "ban"
    items = [
        cand.item_from_statement(s)
        for s in harvest(
            [
                _chat("w", "2026-01-01T10:00:00Z", "Keep it under 90 words."),
                _chat("v", "2026-02-01T10:00:00Z", "No word limit any more, write as much as you need."),
            ],
            Config(),
        ).statements
    ]
    kinds = {i.text: i.kind for i in items}
    assert kinds["Keep it under 90 words."] == "rule" and kinds["No word limit."] == "release"
    text = cand.render(items, {}, ["everywhere"])
    assert "  - kind: release" in text and text.count("kind:") == 1
    back = {i.id: i.kind for i in cand.parse_all(text)[0]}
    assert sorted(back.values()) == ["release", "rule"]
