"""Round 19 review fixes: nothing said once is lost, labels and rule texts never contradict their quote, dates are the
message's own, conflicts are not excused by a guessed `writing`, and the reviewer's invented data scores 0 lost."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

from tonebank import candidates as cand
from tonebank import parsers
from tonebank.config import Config
from tonebank.harvest import harvest
from tonebank.models import Conversation, Turn

FIX = Path(__file__).parent / "fixtures" / "review19"
SCORER = FIX / "score_sets_reviewer.py"


def _run(*args, cwd, check=True):
    r = subprocess.run([sys.executable, "-m", "tonebank", *map(str, args)], cwd=cwd, capture_output=True, text=True)
    if check:
        assert r.returncode == 0, r.stderr
    return r


@pytest.mark.parametrize("name", ["a", "b", "c"])
def test_the_reviewers_held_out_data_loses_nothing(tmp_path, name):
    cfg = tmp_path / "tonebank.toml"
    cfg.write_text((FIX / name / "tonebank.toml").read_text())
    src = {"a": [FIX / "a" / "export.zip", "--claude-code-dir", FIX / "a" / "claude" / "projects"]}.get(
        name, [FIX / name / ("transcripts" if name == "c" else "export.zip")]
    )
    _run("harvest", *src, cwd=tmp_path)
    out = subprocess.run(
        [sys.executable, str(SCORER), str(FIX), name, str(tmp_path / "tonebank" / "candidates.md")],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    head = out.splitlines()[:2]
    assert re.search(r"lost=0 misfiled=0", head[0]), out
    for token in ("scope-leaks=0", "nonexact-quotes=0", "order-violations=0", "date-line-nonmonotone=0"):
        assert token in head[1], out
    truth = int(re.search(r"truth=(\d+)", head[0]).group(1))
    found = int(re.search(r"topic-recall=(\d+)/", head[0]).group(1))
    assert found == truth


def _chat(n, fix, ask="Write an email to a customer about their order.", draft="Hi! Your order is on its way."):
    date = f"2026-{n % 12 + 1:02d}-{n // 12 + 10:02d}"
    turns = [("human", ask), ("assistant", draft), ("human", fix), ("assistant", "Revised."), ("human", "thanks")]
    return {
        "uuid": f"p-{n}",
        "name": f"Probe chat {n}",
        "created_at": f"{date}T10:00:00Z",
        "chat_messages": [
            {"sender": w, "text": t, "created_at": f"{date}T10:0{i}:00Z"} for i, (w, t) in enumerate(turns)
        ],
    }


def stmts(*fixes, **kw):
    data = [_chat(n, f, **kw) for n, f in enumerate(fixes)]
    return harvest(parsers.parse_claude_ai_data(data)[0], Config()).statements


SINGLE = [  # rule-like sentences the reviewer found lost when said once
    ("Bullet points can go, write it as prose.", "bullets"),
    ("Newsletter limit is 500 words now.", "length"),
    ("Hashtags: five at most.", "hashtags"),
    ("Paragraphs of two or three sentences.", "paragraphs"),
    ("Put the date in the subject line.", "subject lines"),
    ("Exclamation marks: one per email at most.", "exclamation marks"),
    ("Word limit's 250 now.", "length"),
    ("Greeting should be 'Hey folks' now.", "greeting"),
    ("Write as 'we' again.", "person (I or we)"),
    ("One emoji per post is plenty.", "emojis"),
]


@pytest.mark.parametrize("text,topic", SINGLE)
def test_a_rule_said_once_is_filed_under_its_topic(text, topic):
    got = [s for s in stmts(text) if s.quote == text]
    assert got and got[0].topic == topic, [(s.topic, s.quote) for s in stmts(text)]


@pytest.mark.parametrize(
    "text",
    [
        "I'm easy about sparkly now.",
        "I've stopped fussing about 'sparkly'.",
        "On reflection sparkly works.",
        "I've come round to sparkly.",
        "Let sparkly back in.",
        "No sparkly, ever again.",
        "Sparkly is not okay.",
        "Emojis are no longer okay.",
    ],
)
def test_take_backs_and_bans_in_a_correction_turn_are_kept(text):
    assert any(s.quote == text for s in stmts(text)), text


@pytest.mark.parametrize("text", ["I've stopped fussing about subject lines.", "I'm easy about sparkly now."])
def test_take_backs_in_a_first_message_are_kept(text):
    got = stmts("Thanks.", ask=f"Write the note to the mill. {text}")
    assert any(s.quote == text for s in got), text


def test_a_topic_with_a_later_take_back_is_not_pre_ticked():
    ban = "Never use 'sparkly'."
    data = [_chat(0, ban), _chat(1, ban), _chat(2, "Thanks.", ask="Write a note. I'm easy about sparkly now.")]
    sts = harvest(parsers.parse_claude_ai_data(data)[0], Config()).statements
    assert any("easy about sparkly" in s.quote for s in sts)
    assert not any(s.checked for s in sts)
    only = harvest(parsers.parse_claude_ai_data(data[:2])[0], Config()).statements
    assert any(s.checked for s in only)  # the same two bans with no later take-back are pre-ticked


@pytest.mark.parametrize(
    "text,kind",
    [
        ("Hashtags aren't allowed any more.", "ban"),
        ("Sparkly is not allowed any more.", "ban"),
        ("Sparkly isn't welcome any more.", "ban"),
        ("Sparkly can stay.", "release"),
        ("Drop the subject line limit, I don't care any more.", "release"),
        ("Hashtags are your call now.", "release"),
        ("I've made my peace with 'scrumptious', use it if it fits.", "release"),
        ("Never use 'scrumptious' again, I was wrong to relax.", "ban"),
    ],
)
def test_labels_match_the_wording_of_the_quote(text, kind):
    got = [s for s in stmts(text) if s.quote == text]
    assert got, text
    if kind == "ban" and got[0].kind == "rule":  # read as a ban rule: that is the right reading too
        assert got[0].rule.startswith(("Never use", "No ")), got[0].rule
    else:
        assert got[0].kind == kind, [(s.kind, s.rule) for s in got]


@pytest.mark.parametrize(
    "text,rule,topic",
    [
        (
            "Actually, exclamation marks are fine in the sign-off line.",
            "exclamation marks are fine in the sign-off line.",
            "exclamation marks",
        ),
        ("Keep paragraphs to three sentences at most.", "Keep paragraphs to three sentences at most.", "paragraphs"),
        ("Hashtags are fine again on posts, up to three.", "Use at most 3 hashtags.", "hashtags"),
        ("Open with 'Dear' and the client's surname.", "Open with 'Dear' and the client's surname.", "greeting"),
    ],
)
def test_a_rule_text_never_garbles_its_quote(text, rule, topic):
    got = [s for s in stmts(text) if s.quote == text]
    assert got and got[0].rule == rule and got[0].topic == topic, [(s.topic, s.rule) for s in got]


def test_a_release_for_one_occasion_keeps_its_words():
    got = [s for s in stmts("'Featherlight' is okay when it's the product name.") if s.kind == "release"]
    assert got and "product name" in got[0].rule


def test_bare_acknowledgements_are_not_statements():
    assert stmts("Fine.") == [] and stmts("Ok") == []
    got = stmts("Fine, keep sparkly in.")
    assert got and got[0].quote == "Fine, keep sparkly in."  # the quote stays whole, the sentence is filed


def test_a_sentence_with_two_unrelated_topic_nouns_is_not_filed_by_the_first():
    from tonebank.topics import topic_of_sentence

    assert topic_of_sentence("Hashtags and emojis are fine now.", {}) is None
    assert topic_of_sentence("Paragraphs of two or three sentences.", {}) == "paragraphs"


# ---------------------------------------------------------------- dates are the message's own


def _conv(cid, created, turns):
    return Conversation(cid, f"Chat {cid}", parsers.parse_ts(created) if created else None, turns, "claude.ai")


def test_the_date_is_that_of_the_message_not_the_chat():
    long_chat = _conv(
        "long",
        "2026-02-04T09:00:00Z",
        [
            Turn("human", "Write a reply.", parsers.parse_ts("2026-02-04T09:00:00Z")),
            Turn("assistant", "Hello.", parsers.parse_ts("2026-02-04T09:01:00Z")),
            Turn("human", "Keep it under 400 words.", parsers.parse_ts("2026-02-04T09:02:00Z")),
            Turn("assistant", "Done.", parsers.parse_ts("2026-09-21T09:00:00Z")),
            Turn("human", "Keep it under 350 words from now on.", parsers.parse_ts("2026-09-21T09:02:00Z")),
        ],
    )
    other = _conv(
        "other",
        "2026-02-09T09:00:00Z",
        [
            Turn("human", "Write a reply.", parsers.parse_ts("2026-02-09T09:00:00Z")),
            Turn("assistant", "Hello.", parsers.parse_ts("2026-02-09T09:01:00Z")),
            Turn("human", "Keep it under 50 words.", parsers.parse_ts("2026-02-09T09:02:00Z")),
        ],
    )
    sts = [s for s in harvest([long_chat, other], Config()).statements if s.topic == "length"]
    assert [(s.date, s.rule) for s in sts] == [
        ("2026-02-04", "Keep it under 400 words."),
        ("2026-02-09", "Keep it under 50 words."),
        ("2026-09-21", "Keep it under 350 words."),
    ]


def test_a_message_late_in_the_evening_west_of_utc_has_its_utc_date_and_sorts_by_it():
    a = _conv(
        "a",
        "2026-03-01T23:30:00-05:00",
        [
            Turn("human", "Write a reply.", parsers.parse_ts("2026-03-01T23:30:00-05:00")),
            Turn("assistant", "Hello.", parsers.parse_ts("2026-03-01T23:31:00-05:00")),
            Turn("human", "Keep it under 90 words.", parsers.parse_ts("2026-03-01T23:32:00-05:00")),
        ],
    )
    b = _conv(
        "b",
        "2026-03-02T05:00:00Z",
        [
            Turn("human", "Write a reply.", parsers.parse_ts("2026-03-02T05:00:00Z")),
            Turn("assistant", "Hello.", parsers.parse_ts("2026-03-02T05:01:00Z")),
            Turn("human", "Keep it under 80 words.", parsers.parse_ts("2026-03-02T05:02:00Z")),
        ],
    )
    sts = [s for s in harvest([b, a], Config()).statements if s.topic == "length"]
    assert [(s.date, s.rule) for s in sts] == [
        ("2026-03-02", "Keep it under 90 words."),
        ("2026-03-02", "Keep it under 80 words."),
    ]


def test_a_chat_date_is_marked_and_an_undated_statement_has_no_date_line():
    stamped = _conv(
        "s",
        "2026-04-01T10:00:00Z",
        [Turn("human", "Write a reply."), Turn("assistant", "Hello."), Turn("human", "Keep it under 90 words.")],
    )
    plain = _conv(
        "p",
        None,
        [Turn("human", "Write a reply."), Turn("assistant", "Hello."), Turn("human", "Keep it under 70 words.")],
    )
    sts = harvest([plain, stamped], Config()).statements
    assert [s.date for s in sts] == ["2026-04-01 (chat date)", ""]
    text = cand.render([cand.item_from_statement(s) for s in sts], {}, ["everywhere"])
    assert "date: 2026-04-01 (chat date)" in text and text.count("- date:") == 1
    back = [i.date for i in cand.parse_all(text)[0]]
    assert back == ["2026-04-01 (chat date)", ""]


def test_two_chats_on_one_day_are_ordered_by_the_time_of_the_message():
    late = _conv(
        "late",
        "2026-05-01T18:00:00Z",
        [
            Turn("human", "Write a reply.", parsers.parse_ts("2026-05-01T18:00:00Z")),
            Turn("assistant", "Hello.", parsers.parse_ts("2026-05-01T18:01:00Z")),
            Turn("human", "Keep it under 60 words.", parsers.parse_ts("2026-05-01T18:02:00Z")),
        ],
    )
    early = _conv(
        "early",
        "2026-05-01T08:00:00Z",
        [
            Turn("human", "Write a reply.", parsers.parse_ts("2026-05-01T08:00:00Z")),
            Turn("assistant", "Hello.", parsers.parse_ts("2026-05-01T08:01:00Z")),
            Turn("human", "Keep it under 90 words.", parsers.parse_ts("2026-05-01T08:02:00Z")),
        ],
    )
    for order in ([late, early], [early, late]):
        sts = [s for s in harvest(order, Config()).statements if s.topic == "length"]
        assert [s.rule for s in sts] == ["Keep it under 90 words.", "Keep it under 60 words."]


# ---------------------------------------------------------------- quotes, labels and parsing details


def test_a_quote_is_the_exact_slice_even_with_double_spaces_and_line_breaks():
    fix = "Thanks.  The weather is grim.\nNever   use 'splendid'.\nI am away on Monday."
    got = [s for s in stmts(fix) if s.topic.startswith("phrase")]
    assert got and got[0].quote in fix and "  " in got[0].quote
    assert "\n" not in got[0].quote and "weather" not in got[0].quote


def test_a_rules_list_quote_is_the_one_line_not_the_whole_list():
    ask = "My rules for posts:\n- Never use 'splendid'.\n- Use at most 3 hashtags.\n- Sign off with 'Best, Tom'."
    got = stmts("Thanks.", ask=ask)
    quotes = {s.quote for s in got}
    assert "Never use 'splendid'." in quotes or "- Never use 'splendid'." in quotes
    assert not any("hashtags" in s.quote and "splendid" in s.quote for s in got)


def test_a_ban_is_labelled_in_the_file_and_read_back():
    sts = stmts("Never use 'scrumptious'.", "Never use 'scrumptious' again, I was wrong to relax.")
    text = cand.render([cand.item_from_statement(s) for s in sts], {}, ["everywhere"])
    assert "  - kind: ban" in text
    assert [i.kind for i in cand.parse_all(text)[0]] == ["rule", "ban"]


def test_seen_counts_chats_not_statements():
    ts = parsers.parse_ts
    chat = _conv(
        "twice",
        "2026-06-01T10:00:00Z",
        [
            Turn("human", "Write a reply.", ts("2026-06-01T10:00:00Z")),
            Turn("assistant", "Hello there.", ts("2026-06-01T10:01:00Z")),
            Turn("human", "Keep it under 90 words.", ts("2026-06-01T10:02:00Z")),
            Turn("assistant", "Hello again.", ts("2026-06-01T10:03:00Z")),
            Turn("human", "Keep it under 90 words, I said.", ts("2026-06-01T10:04:00Z")),
        ],
    )
    sts = [s for s in harvest([chat], Config()).statements if s.topic == "length"]
    assert len(sts) == 2 and all(s.recurrence == 1 for s in sts)
    assert not any(s.checked for s in sts)  # one chat is not two


def test_a_hand_written_rule_under_a_new_scope_heading_is_not_filed_under_the_previous_topic():
    text = (
        "# tonebank candidates\n\n<!-- tonebank:candidates v2 -->\n\n"
        "## Scope: one\n\n### Topic: greeting\n\n- [x] Open with 'Hi'. <!-- id:aaaaaaaa -->\n"
        '  - date: 2026-01-01\n  - chat: "c"\n  - quote: "Open with Hi."\n  - seen: 1 chat states this rule\n\n'
        "## Scope: two\n\n- [x] Keep it short.\n"
    )
    items = cand.parse_all(text)[0]
    mine = [i for i in items if i.text == "Keep it short."]
    assert mine and mine[0].scope == "two" and mine[0].topic == "unsorted"


# ---------------------------------------------------------------- build: conflicts and duplicate rules


def _cands(tmp, rows):
    """rows: (scope, topic, rule, quote, writing, checked) -> a candidates.md file."""
    items = [
        cand.Item(sc, tp, rule, ck, f"{n:08x}", date=f"2026-01-0{n + 1}", chat="c", quote=q, seen=1, writing=w)
        for n, (sc, tp, rule, q, w, ck) in enumerate(rows)
    ]
    path = tmp / "tonebank" / "candidates.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(cand.render(items, {}, ["everywhere"]), encoding="utf-8")


def test_strict_build_exits_1_for_two_sign_offs_whatever_their_writing(tmp_path):
    _cands(
        tmp_path,
        [
            (
                "everywhere",
                "sign-off",
                "Sign off with 'Fly high, Ilsabet'.",
                "Sign off with 'Fly high, Ilsabet'.",
                "email",
                True,
            ),
            (
                "everywhere",
                "sign-off",
                "Sign off with 'Wind's up, Ilsabet'.",
                "From now on sign off with 'Wind's up, Ilsabet'.",
                "social",
                True,
            ),
        ],
    )
    r = _run("build", "--strict", cwd=tmp_path, check=False)
    assert r.returncode == 1 and "disagree" in r.stderr
    assert _run("build", "--force", cwd=tmp_path).returncode == 0  # without --strict it is a warning only


def test_a_kind_limited_in_the_quote_is_not_a_conflict_and_the_exception_is_built(tmp_path):
    _cands(
        tmp_path,
        [
            (
                "everywhere",
                "phrase 'featherlight'",
                "Never use 'featherlight'.",
                "Never use 'featherlight'.",
                "general",
                True,
            ),
            (
                "everywhere",
                "phrase 'featherlight'",
                "'Featherlight' is okay when it's the product name.",
                "'Featherlight' is okay when it's the product name.",
                "general",
                True,
            ),
        ],
    )
    r = _run("build", "--strict", cwd=tmp_path)
    skill = (tmp_path / "tonebank" / "skills" / "everywhere-style" / "SKILL.md").read_text()
    assert "product name" in skill and "featherlight" in skill.lower()
    assert r.returncode == 0


def test_a_limit_and_make_it_shorter_can_both_hold(tmp_path):
    _cands(
        tmp_path,
        [
            ("everywhere", "length", "Keep it under 120 words.", "Keep it under 120 words.", "email", True),
            ("everywhere", "length", "Make it shorter.", "Make it shorter.", "email", True),
        ],
    )
    assert _run("build", "--strict", cwd=tmp_path).returncode == 0


def test_an_identical_rule_ticked_for_general_and_one_kind_of_writing_is_built_once(tmp_path):
    _cands(
        tmp_path,
        [
            ("everywhere", "exclamation marks", "No exclamation marks.", "No exclamation marks.", "general", True),
            (
                "everywhere",
                "exclamation marks",
                "No exclamation marks.",
                "No exclamation marks, please.",
                "email",
                True,
            ),
            ("everywhere", "greeting", "Open with 'Hi'.", "Open with Hi.", "email", True),
        ],
    )
    _run("build", cwd=tmp_path)
    skill = (tmp_path / "tonebank" / "skills" / "everywhere-style" / "SKILL.md").read_text()
    assert skill.count("No exclamation marks.") == 1


def test_harvest_merge_reports_pre_ticks_and_kept_ticks_separately(tmp_path):
    ex = Path(__file__).resolve().parents[1] / "examples"
    _run("harvest", ex / "claude-export.zip", "--config", ex / "tonebank.toml", cwd=tmp_path)
    path = tmp_path / "tonebank" / "candidates.md"
    text = path.read_text()
    first = text.index("- [ ] ")
    path.write_text(text[:first] + "- [x] " + text[first + 6 :])
    r = _run("harvest", ex / "claude-export.zip", "--config", ex / "tonebank.toml", "--merge", cwd=tmp_path)
    assert "ticked by the pre-tick rule" in r.stdout and "--merge kept your own ticks" in r.stdout
