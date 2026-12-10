"""Regression tests for independent review round 17 (each fails on the round-16 code, 7add2ee).

Every axis has mention nouns and a generic take-back holds the rule; a limit that names its own kind of writing
anywhere in the sentence is scoped, in harvest and in build; a ban whose own phrase holds a release word is not held by
its own restatement; a comma list keeps its last unquoted idiom whole.
"""

import sys
from pathlib import Path

import pytest
from test_round12 import _chat

from tonebank.cli import _resolved_items
from tonebank.config import Config
from tonebank.harvest import harvest

sys.path.insert(0, str(Path(__file__).parent / "realistic"))

DAYS = ["01-05", "02-05", "03-05", "04-05", "05-05", "06-05", "07-05", "08-05"]


def _built(rules, draft="A fresh note.", drafts=None, titles=None):
    chats = [
        _chat(
            i,
            f"2026-{DAYS[i]}",
            r,
            draft=(drafts[i] if drafts else draft),
            **({"title": titles[i]} if titles else {}),
        )
        for i, r in enumerate(rules)
    ]
    items, conflicts, _ = _resolved_items(harvest(chats, Config(), None, None, 1))
    return [i.text for i in items if i.checked], items, conflicts


LONG_SENTENCE = (
    "The shop is open and the pots are glazed and the shelves are full and the staff are ready and the kettle is on."
)
# rule -> (nouns a user may name it by, a draft that breaks it)
AXIS_NOUNS = {
    "Keep each sentence under 16 words.": (
        ["Sentence length", "Sentences", "Long sentences", "Sentence limit", "Sentence count"],
        LONG_SENTENCE,
    ),
    "Write in the first person singular ('I', not 'we').": (
        ["Person", "I or we", "First person", "We or I", "I/we", "Pronouns"],
        "We are open.",
    ),
    "Make it less formal.": (["Formality", "Formal", "Tone", "Register", "Formal or casual"], "Dear sir, we write."),
    "Use British spelling.": (["Spelling", "British or American", "UK or US spelling", "Colour spelling"], "A colour."),
    "No emojis.": (["Emojis", "Emoji use", "Smileys"], "A note 🙂."),
    "No exclamation marks.": (["Exclamation marks", "Exclamation points", "Bangs"], "A note!!"),
    "Use at most 3 hashtags.": (["Hashtags", "Hashtag count", "Tags"], "A note #a #b #c #d #e"),
    "Keep it under 90 words.": (["Word count", "Word limit", "Length", "Wordiness"], "A note " + "word " * 100),
    "Keep the subject line under 60 characters.": (["Subject line length", "Subject lines", "Subjects"], "Subject: x"),
    "Use at most 3 bullets.": (["Bullets", "Bullet points", "Bullet count"], "- a\n- b\n- c\n- d\n- e"),
}
TEMPLATES = ["{n} is up to you now.", "{n} doesn't matter now.", "{n} is your call."]


def test_every_axis_names_its_mention_nouns():
    from tonebank import retract

    for rule, (nouns, _d) in AXIS_NOUNS.items():
        axis = retract.axis_of(rule)
        assert axis is not None, rule
        for n in nouns:
            r = retract.Release("c", "2026-09-01", "everywhere", f"{n} is up to you now.")
            assert retract.mentions_axis(r, axis), (rule, n)


@pytest.mark.parametrize(
    "rule,noun,template",
    [(r, n, t) for r, (ns, _d) in AXIS_NOUNS.items() for n in ns[:2] for t in TEMPLATES],
    ids=lambda v: v if isinstance(v, str) else None,
)
def test_a_generic_take_back_that_names_the_axis_holds_the_rule(rule, noun, template):
    got, _items, _c = _built([rule, rule, rule, template.format(n=noun)], draft=AXIS_NOUNS[rule][1])
    assert rule not in got, (rule, noun, template, got)


@pytest.mark.parametrize("rule", list(AXIS_NOUNS))
def test_every_axis_rule_is_built_when_restated(rule):
    got, _i, _c = _built([rule, rule, rule], draft=AXIS_NOUNS[rule][1])
    assert rule in got, (rule, got)


# ------------------------------------- H2: a limit that names its kind of writing, anywhere in the sentence


SCOPED_WORDINGS = [
    "On social posts, at most 3 emojis.",
    "on social posts, at most 3 emojis",
    "At most 3 emojis on social posts.",
    "For Snapboard captions, at most 3 emojis.",
    "On Snapboard posts, use at most 3 emojis.",
    "Use at most 3 emojis in social posts.",
]
EMAIL = "Reply to an email enquiry"
POST = "Snapboard post about the harvest"


@pytest.mark.parametrize("wording", SCOPED_WORDINGS)
def test_a_limit_that_names_its_kind_of_writing_anywhere_in_the_sentence_is_scoped(wording):
    chats = [_chat(0, "2026-01-05", wording, title="Note")]
    got = harvest(chats, Config(), None, None, 1).candidates
    assert [(c.text, c.task, c.scoped) for c in got] == [("Use at most 3 emojis.", "social", True)]


def test_a_leading_task_phrase_for_a_zero_limit_and_a_words_limit_is_scoped():
    for fix, task in (("For newsletters, no emojis.", "email"), ("In emails, keep it under 100 words.", "email")):
        got = harvest([_chat(0, "2026-01-05", fix, title="Note")], Config(), None, None, 1).candidates
        assert [(c.task, c.scoped) for c in got] == [(task, True)], fix


def _export(tmp_path, rules, titles, days=None):
    from fourteenth_make import build_convs, write

    days = days or ["2026-01-05", "2026-02-05", "2026-06-05", "2026-07-05", "2026-08-05"]
    chats = [
        (t, d, "Write a note.", "A fresh note 🙂.", r, "Here is a rewrite.")
        for r, t, d in zip(rules, titles, days, strict=False)
    ]
    write(tmp_path, build_convs(chats, "r17"), name="export.zip")
    return tmp_path / "export.zip"


def _cli(tmp_path, *args):
    import contextlib
    import io

    from tonebank.cli import main

    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = main([*args])
    return rc, out.getvalue(), err.getvalue()


@pytest.mark.parametrize("new", SCOPED_WORDINGS)
def test_emails_keep_their_emoji_ban_and_social_posts_keep_their_limit_in_the_built_skill(new, tmp_path):
    z = _export(tmp_path, ["No emojis.", "No emojis.", new, new], [EMAIL, EMAIL, POST, POST])
    out = tmp_path / "tb"
    assert _cli(tmp_path, "harvest", str(z), "--out", str(out))[0] == 0
    rc, _o, err = _cli(
        tmp_path, "build", "--strict", "--out", str(out), "--skills-dir", str(tmp_path / "sk"), "--no-zip"
    )
    skill = (tmp_path / "sk" / "everywhere-style" / "SKILL.md").read_text()
    assert rc == 0, err
    assert "No emojis." in skill and "Use at most 3 emojis." in skill, skill


def test_an_unscoped_newer_limit_replaces_the_older_one_and_candidates_md_says_so(tmp_path):
    z = _export(
        tmp_path,
        ["No emojis.", "No emojis.", "Use at most 3 emojis.", "Use at most 3 emojis."],
        [EMAIL, EMAIL, POST, POST],
    )
    out = tmp_path / "tb"
    _cli(tmp_path, "harvest", str(z), "--out", str(out))
    text = (out / "candidates.md").read_text()
    assert "superseded" in text.lower()
    rc, _o, err = _cli(
        tmp_path, "build", "--strict", "--out", str(out), "--skills-dir", str(tmp_path / "sk"), "--no-zip"
    )
    skill = (tmp_path / "sk" / "everywhere-style" / "SKILL.md").read_text()
    assert rc == 0, err
    assert "No emojis." not in skill and "Use at most 3 emojis." in skill


def test_strict_fails_and_says_why_when_the_build_drops_a_ticked_rule(tmp_path):
    z = _export(
        tmp_path,
        ["No emojis.", "No emojis.", "Use at most 3 emojis.", "Use at most 3 emojis."],
        [EMAIL, EMAIL, POST, POST],
    )
    out = tmp_path / "tb"
    _cli(tmp_path, "harvest", str(z), "--out", str(out))
    cand = out / "candidates.md"
    cand.write_text(cand.read_text().replace("- [ ] No emojis.", "- [x] No emojis."))
    rc, _o, err = _cli(
        tmp_path, "build", "--strict", "--out", str(out), "--skills-dir", str(tmp_path / "sk"), "--no-zip"
    )
    assert rc == 1 and "dropped" in err, (rc, err)


# ------------------------------------------ M1: a ban whose own phrase holds a release word, and honest held reasons

IDIOMS = ["over the moon", "back to basics", "off-the-shelf", "game over", "back-to-back", "all out", "on the way out"]


@pytest.mark.parametrize("phrase", IDIOMS)
@pytest.mark.parametrize("again", ["Never say {p}.", "Don't say {p}.", "No {p}.", "Stop saying {p}.", "Avoid {p}."])
def test_a_ban_whose_phrase_holds_a_release_word_is_held_by_nothing_when_restated(phrase, again):
    rule = f"Never say {phrase}."
    got, items, conflicts = _built(
        [rule, again.format(p=phrase), again.format(p=phrase)], draft=f"A note that is {phrase}."
    )
    assert any(phrase in t for t in got), (got, conflicts)
    assert not any("taken back" in c for c in conflicts), conflicts


def test_a_held_reason_is_a_sentence_that_is_about_the_rule():
    rules = [
        "Make it less formal.",
        "Make it less formal.",
        "Make it less formal.",
        "I'm relaxed about 'luscious' these days.",
    ]
    got, _i, conflicts = _built(rules, draft="Dear sir, we write.")
    assert "Make it less formal." in got, (got, conflicts)
    rules = ["Use at most 4 hashtags.", "Use at most 4 hashtags.", "'Superfood' remains off limits."]
    got, _i, conflicts = _built(rules, draft="A note #a #b #c #d #e #f")
    assert "Use at most 4 hashtags." in got, (got, conflicts)


def test_a_newer_single_formality_value_is_listed_against_the_repeated_one_with_the_newer_marked():
    rules = ["Make it less formal.", "Make it less formal.", "Make it less formal.", "Make it a bit more formal."]
    got, items, conflicts = _built(rules, draft="Dear sir, we write.")
    assert not any("formal" in t for t in got)
    assert any("NEWER" in c and "more formal" in c for c in conflicts), conflicts


# ------------------------------------------------ M3: the last unquoted item of a comma list stays whole


@pytest.mark.parametrize(
    "fix,draft,want",
    [
        (
            "Never use whizz-bang, dinky, plug and play",
            "A dinky, whizz-bang, basically plug and play kettle.",
            "plug and play",
        ),
        (
            "Never use whizz-bang, dinky, grab and go",
            "A dinky, whizz-bang kettle, basically grab and go.",
            "grab and go",
        ),
        ("never say bread and butter or over the moon", "Our bread and butter is over the moon.", "bread and butter"),
        ("never say flotsam, odds and ends", "Flotsam and odds and ends.", "odds and ends"),
    ],
)
def test_an_unquoted_idiom_in_a_comma_list_stays_whole(fix, draft, want):
    got, _items, _c = _built([fix, fix], draft=draft)
    text = " ".join(got)
    assert f"'{want}'" in text, got
    first = want.split()[0]
    assert f"'{first}'" not in text, got


def test_a_plain_list_with_a_final_and_still_splits_when_the_draft_lacks_the_phrase():
    got, _i, _c = _built(["Never use flashy, bold and loud", "Never use flashy, bold and loud"], draft="A flashy note.")
    text = " ".join(got)
    assert "'bold'" in text and "'loud'" in text, got


# ------------------------------------------------------------------ L5: more ways of saying a ban still stands

REAFFIRMED = [
    "Still avoiding 'briny', just to be clear.",
    "'Briny' remains off limits.",
    "'Briny' remains banned.",
    "My view on 'briny' hasn't changed: keep it out.",
    "My position on 'briny' hasn't changed.",
    "I'm not lifting the 'briny' ban.",
    "Still steering clear of 'briny', as before.",
    "Again, never briny.",
]


@pytest.mark.parametrize("again", REAFFIRMED)
def test_a_ban_that_is_reaffirmed_in_these_wordings_stays_built(again):
    got, _i, conflicts = _built(["Never use 'briny'.", "Never use 'briny'.", again], draft="A briny note.")
    assert any("briny" in t for t in got), (got, conflicts)


# ------------------------------------------------------- L8: a name that heads three chat titles is the user's own


def test_a_freelancers_own_name_without_a_business_word_that_heads_titles_is_hers_and_the_clients_are_not_suggested():
    import tempfile
    from dataclasses import replace

    import evalset

    from tonebank.scopes import suggest_scopes

    script, _mod, cc = evalset.SETS["eighteenc"]
    with tempfile.TemporaryDirectory() as d:
        convs = evalset.make(script, Path(d) / "x", cc)
    swapped = [
        replace(
            c,
            title=c.title.replace("Pennywhistle Copy", "Pennywhistle Words"),
            turns=[replace(t, text=t.text.replace("Pennywhistle Copy", "Pennywhistle Words")) for t in c.turns],
        )
        for c in convs
    ]
    info: dict = {}
    names = [s.name for s in suggest_scopes(swapped, Config(), info=info)]
    assert "cobbleside" not in names and "harbourlight" not in names, (names, info)
