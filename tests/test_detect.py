import pytest

from tonebank import detect
from tonebank.models import Conversation, Turn

THRESH = 3


def corrects(text):
    return detect.score_turn(text)[0] >= THRESH


def rules(text):
    _, sents, _ = detect.score_turn(text)
    return [r for s in sents if s.action >= 2 for r in [detect.normalise_rule(s.text)] if r]


TRUE_POSITIVES = [
    "No, shorter please.",
    "Too formal.",
    "That's too formal, more casual please.",
    "Don't start with 'I hope this finds you well'.",
    'Never say "circle back".',
    "Stop opening with 'Dear valued customer'.",
    "Can you make it shorter?",
    "Make it a bit more casual",
    "I said keep it casual",
    "Sign off with 'Cheers, Sam'",
    "No emojis please",
    "Great, but a little long",
    "It sounds too salesy.",
    "It sounds like AI.",
    "It's not casual enough",
    "I want it more casual",
    "Keep it under 50 words.",
    "Remove the exclamation marks",
    "Shorter, and no exclamation marks.",
    "Change 'valued customer' to 'Hi there'.",
    "Use 'Hi' instead of 'Dear'.",
    "Too much jargon.",
    "I don't want it to sound like a template.",
    "This is wrong, that's not what I meant.",
    "Always sign off with my first name.",
    "Rewrite it, it's too wordy",
    "Less formal, and don't use 'kind regards'",
    "Please keep emails short and friendly.",
    "Never be so pushy.",
    "I said no exclamation marks.",
    "I told you to keep it short",
]

NON_CORRECTIONS = [
    "Thanks, perfect",
    "Perfect.",
    "Great, thanks!",
    "Thanks, that's good.",
    "Looks good, send it.",
    "No problem, thanks",
    "No worries",
    "Don't worry about it",
    "Never mind, I found it",
    "Don't forget to add the price",
    "What's the difference between a subject line and a preheader?",
    "Is this too formal?",
    "Why did you say that?",
    "How long should it be?",
    "Now write one for Snapboard",
    "Write a new email to the supplier",
    "Can you write a follow-up email to the supplier?",
    "Great, now do the same for the Chatterwall caption",
    "Yes please",
    "Ok",
    "Let's move on to the next customer",
    "Draft a reply to Sam about Tuesday",
    "",
    "No, thanks, that's perfect",
    "I love it",
    "Could you translate that into French?",
    "Never been to Tarnholt before, any tips?",
    "Don't you think this is better?",
    "Longer term, what is the plan?",
    "I said hello to Sam yesterday",
    "Make a list of 5 ideas",
    "Make sure to include the date",
    "Can you also add a section on pricing?",
    "Please make a table of the options",
    "How much longer will the bake take?",
    "I need less money for the budget",
    "It is no longer available",
    "The bakery is too hot in July",
    "No, perfect. Love the tone.",
    "No, that's great, I love the voice",
]


@pytest.mark.parametrize("text", TRUE_POSITIVES)
def test_true_positives(text):
    assert corrects(text), (text, detect.score_turn(text)[0])


@pytest.mark.parametrize("text", NON_CORRECTIONS)
def test_non_corrections(text):
    assert not corrects(text), (text, detect.score_turn(text)[0])


def test_long_pasted_turns_are_ignored():
    text = "Don't forget this. " * 100
    score, sents, skipped = detect.score_turn(text)
    assert (score, sents, skipped) == (0, [], True)


def test_code_fences_and_quote_blocks_are_ignored():
    assert not corrects("Here is the log:\n```\nnever stop, too long, don't\n```\nthanks")
    assert not corrects("> don't use that\n> too formal\nOk")


def test_cues_are_reported():
    _, sents, _ = detect.score_turn("Too formal, and don't use 'kind regards'.")
    names = {c for s in sents for c in s.cues}
    assert {"too_adj", "dont", "quoted_style_verb"} <= names


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("No, shorter please.", ["Make it shorter."]),
        ("It's too formal.", ["Avoid being too formal."]),
        ("It sounds too salesy.", ["Avoid sounding too salesy."]),
        ("It sounds like AI.", ["Avoid sounding like AI."]),
        ("I said keep it casual", ["Keep it casual."]),
        ("I want it more casual", ["Make it more casual."]),
        ("I don't want it to sound like a template.", ["Do not sound like a template."]),
        ("Sign off with 'Cheers, Sam'", ["Sign off with 'Cheers, Sam'."]),
        ("No emojis please", ["No emojis."]),
        ("Too much jargon.", ["Avoid too much jargon."]),
        ("Great, but a little long", ["Avoid being too long."]),
        ("It's not casual enough", ["Be more casual."]),
        ("Shorter. Keep it under 30 words.", ["Make it shorter.", "Keep it under 30 words."]),
        ("Don't start with 'I hope this finds you well'.", ["Don't start with 'I hope this finds you well'."]),
    ],
)
def test_normalise_rules(text, expected):
    assert rules(text) == expected


def test_normalise_rejects_empty_and_one_word():
    assert detect.normalise_rule("No.") is None
    assert detect.normalise_rule("Thanks!") is None
    assert detect.normalise_rule("") is None


def test_edit_without_style_content_is_a_correction_but_not_a_rule():
    # "Rewrite it" is corrective (score 2 + 'tone') but names nothing reusable
    assert rules("Rewrite it, the tone is off") == []
    assert rules("Change the pickup time to 5pm please") == []


def test_quoted_phrases():
    assert detect.quoted_phrases("don't say 'hi there' or \"hey you\" or “yo yo”") == ["hi there", "hey you", "yo yo"]
    assert detect.quoted_phrases("it's Sam's and don't") == []


def conv(turns):
    return Conversation("c", "t", None, [Turn(r, t) for r, t in turns], "claude.ai")


def test_only_turns_after_assistant_count():
    c = conv([("human", "Too formal."), ("assistant", "ok"), ("human", "Thanks")])
    assert detect.analyse(c)[0] == []
    c = conv([("human", "Write it"), ("assistant", "Dear Sir"), ("human", "Too formal.")])
    found, _ = detect.analyse(c)
    assert len(found) == 1 and found[0].index == 2 and found[0].rules == ["Avoid being too formal."]


def test_pairs_need_compliance():
    base = [("human", "Write it"), ("assistant", "Dear Sir, I hope this finds you well. Long long text here.")]
    ok = conv([*base, ("human", "Don't use 'I hope this finds you well'."), ("assistant", "Hi Sam. Long text.")])
    assert detect.analyse(ok)[0][0].pairs[0] is not None
    still = conv(
        [
            *base,
            ("human", "Don't use 'I hope this finds you well'."),
            ("assistant", "Dear Sir, I hope this finds you well. Long long text here again."),
        ]
    )
    assert detect.analyse(still)[0][0].pairs == [None]
    absent = conv(
        [
            ("human", "Write it"),
            ("assistant", "Hello there"),
            ("human", "Don't use 'I hope this finds you well'."),
            ("assistant", "Hi Sam."),
        ]
    )
    assert detect.analyse(absent)[0][0].pairs == [None]
    again = conv(
        [
            *base,
            ("human", "Don't use 'I hope this finds you well'."),
            ("assistant", "Hi Sam. Long text."),
            ("human", "No, still too formal."),
        ]
    )
    assert detect.analyse(again)[0][0].pairs == [None]  # the next turn was corrected again: not trusted
    same = conv(
        [
            ("human", "x"),
            ("assistant", "Dear Sir, hello there friend"),
            ("human", "Too formal."),
            ("assistant", "Dear Sir, hello there friend"),
        ]
    )
    assert detect.analyse(same)[0][0].pairs == [None]


def test_shorter_requires_shorter_after():
    longer = conv(
        [
            ("human", "x"),
            ("assistant", "short one"),
            ("human", "Make it shorter."),
            ("assistant", "a much longer reply than before, ironically"),
        ]
    )
    assert detect.analyse(longer)[0][0].pairs == [None]
    shorter = conv(
        [
            ("human", "x"),
            ("assistant", "a much longer reply than before, ironically"),
            ("human", "Make it shorter."),
            ("assistant", "short one"),
        ]
    )
    assert detect.analyse(shorter)[0][0].pairs[0].after == "short one"


def test_word_limit_checked_and_required_phrase():
    over = conv(
        [
            ("human", "x"),
            ("assistant", "one two three four five six"),
            ("human", "Keep it under 3 words."),
            ("assistant", "one two three four"),
        ]
    )
    assert detect.analyse(over)[0][0].pairs == [None]
    under = conv(
        [
            ("human", "x"),
            ("assistant", "one two three four five six"),
            ("human", "Keep it under 3 words."),
            ("assistant", "one two"),
        ]
    )
    assert detect.analyse(under)[0][0].pairs[0] is not None
    missing = conv(
        [
            ("human", "x"),
            ("assistant", "Hi.\n\nBody text.\n\nBest, Bob"),
            ("human", "Sign off with 'Cheers, Sam'"),
            ("assistant", "Hi.\n\nBody text.\n\nBest, Bob again"),
        ]
    )
    assert detect.analyse(missing)[0][0].pairs == [None]
    hit = conv(
        [
            ("human", "x"),
            ("assistant", "Hi.\n\nBody text.\n\nBest, Bob"),
            ("human", "Sign off with 'Cheers, Sam'"),
            ("assistant", "Hi.\n\nBody text.\n\nCheers, Sam"),
        ]
    )
    p = detect.analyse(hit)[0][0].pairs[0]
    assert (p.before, p.after) == ("Best, Bob", "Cheers, Sam")


def test_long_turn_counted():
    c = conv([("human", "x"), ("assistant", "y"), ("human", "word " * 400)])
    assert detect.analyse(c)[1] == 1


def test_truncate():
    assert detect._truncate("a b c") == "a b c"
    out = detect._truncate("word " * 100)
    assert out.endswith("...") and len(out) <= 203
