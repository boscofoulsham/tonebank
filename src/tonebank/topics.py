"""Topics: what a statement is about. tonebank files every rule-like statement in the history of its topic and scope.

It never decides which statement is current. A topic is a heading in candidates.md (greeting, sign-off, length,
formality, emojis, a banned phrase ...). Statements are listed under it in time order, so a rule that was narrowed,
changed or taken back sits next to the rules it changed.
"""

from __future__ import annotations

import re

from .releases import QUOTE_RE, release_language
from .rulekinds import conflict_key, structured_rules

GREETING = "greeting"
SIGNOFF = "sign-off"
LENGTH = "length"
SENTENCES = "sentence length"
SUBJECTS = "subject lines"
PARAGRAPHS = "paragraphs"
BULLETS = "bullets"
HASHTAGS = "hashtags"
EMOJIS = "emojis"
EXCLAIM = "exclamation marks"
FORMALITY = "formality"
PERSON = "person (I or we)"
SPELLING = "spelling"
FORMATTING = "formatting"
TONE = "tone and wording"
UNSORTED = "unsorted"

TOPIC_ORDER = [
    GREETING,
    SIGNOFF,
    LENGTH,
    SENTENCES,
    SUBJECTS,
    PARAGRAPHS,
    BULLETS,
    FORMALITY,
    PERSON,
    SPELLING,
    EMOJIS,
    HASHTAGS,
    EXCLAIM,
    FORMATTING,
]  # phrase topics follow, then TONE, then UNSORTED

_UNIT_TOPIC = {
    "words": LENGTH,
    "characters": LENGTH,
    "sentences": SENTENCES,
    "sentence-words": SENTENCES,
    "subjects": SUBJECTS,
    "paragraphs": PARAGRAPHS,
    "bullets": BULLETS,
    "hashtags": HASHTAGS,
    "emojis": EMOJIS,
    "exclamation marks": EXCLAIM,
}
_COUNTED = {"emojis": EMOJIS, "hashtags": HASHTAGS, "exclamation marks": EXCLAIM, "bullets": BULLETS}

_INFORMAL = re.compile(
    r"\b(?:less formal|too formal|more casual|more informal|chattier|too corporate|too stiff|stuffy|relaxed|"
    r"conversational|less corporate|less stiff|chill|laid[- ]back|super corporate|so corporate|very corporate)\b",
    re.I,
)
_FORMAL = re.compile(
    r"\b(?:more formal|more professional|too casual|too chatty|too informal|more polished|less casual|less chatty)\b",
    re.I,
)
_TONE_LENGTH = re.compile(
    r"\b(?:shorter|longer|more concise|briefer|tighter|too (?:long|short|wordy|brief|lengthy|verbose))\b", re.I
)

# Words that say what a sentence is about when no rule shape read it. A sentence that matches more than one is not
# filed by them (it goes to `unsorted`), so a statement is never put under a topic by a chance word.
_NOUNS: list[tuple[str, re.Pattern[str]]] = [
    (SUBJECTS, re.compile(r"\bsubject[\s-]*lines?\b", re.I)),
    (SENTENCES, re.compile(r"\bsentences?\b", re.I)),
    (PARAGRAPHS, re.compile(r"\bparagraphs?\b", re.I)),
    (BULLETS, re.compile(r"\bbullet(?:s|\s+points?)?\b", re.I)),
    (HASHTAGS, re.compile(r"\bhashtags?\b", re.I)),
    (EMOJIS, re.compile(r"\b(?:emojis?|emoticons?|smileys?)\b", re.I)),
    (EXCLAIM, re.compile(r"\b(?:exclamation\s+(?:marks?|points?)|exclamations?|bangs?)\b", re.I)),
    (
        FORMATTING,
        re.compile(
            r"\b(?:serial\s+comma|oxford\s+comma|bold|italics?|headings?|capital\s+letters|contractions?)\b", re.I
        ),
    ),
    (PERSON, re.compile(r"['\"\u2018\u201c](?:we|I)['\"\u2019\u201d]|\bfirst\s+person\b", re.I)),
    (SPELLING, re.compile(r"\b(?:spelling|british|american|uk english|us english)\b", re.I)),
    (SIGNOFF, re.compile(r"\bsign[\s-]*offs?\b|\bsign\s+off\b|\bsigning\s+off\b|\bclosing\s+line\b", re.I)),
    (GREETING, re.compile(r"\bgreetings?\b|\bopen(?:ing|er)?\s+(?:line|with)\b|\bstart\s+with\b", re.I)),
    (FORMALITY, re.compile(r"\b(?:formal|formality|casual|informal|stiff|relaxed|corporate|chatty|register)\b", re.I)),
    (LENGTH, re.compile(r"\b(?:words|word\s+(?:count|limit)|length|lengths|long|short|brief|concise)\b", re.I)),
]
_PRONOUN = re.compile(r"\b(?:it|that|this\s+one|that\s+one|those|these|them|the\s+word)\b", re.I)
_ABOUT_A_WORD = re.compile(
    r"\b(?:use|using|say|saying|write|writing|come\s+back|bring|ban|banned|allowed|fine|ok|okay|forbidden|stand|stays)\b",
    re.I,
)


def phrase_key(phrase: str) -> str:
    """Identity of a phrase as a topic: its lower-case words, hyphens and punctuation folded away."""
    return " ".join(re.findall(r"[a-z0-9À-ɏ]+", re.sub(r"[-‐-―]", " ", phrase.lower())))


def phrase_topic(phrase: str) -> str:
    return f"phrase '{phrase_key(phrase)}'"


def _structured_topic(text: str) -> str | None:
    got = structured_rules(text)
    if not got:
        return None
    r = got[0]
    if r.kind in ("greeting", "opener"):
        return GREETING
    if r.kind == "signoff":
        return SIGNOFF
    if r.kind == "spelling":
        return SPELLING
    if r.kind == "person":
        return PERSON
    if r.kind == "replace":
        return phrase_topic(r.value.split(">")[0])
    if r.kind in ("ban", "use"):
        return phrase_topic(r.value.partition(":")[2] if r.kind == "opener" else r.value)
    if r.kind == "lift":
        return phrase_topic(r.value)
    if r.kind == "limit":
        unit = r.group.split(":", 1)[-1]
        return SUBJECTS if unit.startswith("subject") else _UNIT_TOPIC.get(unit, unit or FORMATTING)
    if r.kind == "format":
        for noun, topic in _COUNTED.items():
            if r.value == noun or r.value.startswith(noun + " "):
                return topic
        return FORMATTING
    return None


def topic_of_rule(text: str) -> str:
    """The topic of a rule sentence as tonebank writes it ("Never use 'raw'.", "Keep it under 100 words.")."""
    t = _structured_topic(text)
    if t:
        return t
    ck = conflict_key(text)
    if ck and ck[0] == "formality":
        return FORMALITY
    if _INFORMAL.search(text) and not _FORMAL.search(text) or _FORMAL.search(text) and not _INFORMAL.search(text):
        return FORMALITY
    if _TONE_LENGTH.search(text):
        return LENGTH
    return TONE


def topic_of_sentence(sentence: str, phrases: dict[str, str], draft: str = "") -> str | None:
    """The topic a statement with no rule shape talks about, or None. `phrases` are the banned or replaced phrases
    that rules of the same scope have named (key -> as written). A quoted phrase, or a known phrase written plainly,
    names its topic; so does exactly one topic noun; a bare "it" names the one known phrase the draft it answers used."""
    quoted = [phrase_key(next(g for g in m.groups() if g)) for m in QUOTE_RE.finditer(sentence)]
    hits = {k for k in quoted if k in phrases}
    if len(hits) == 1:
        return f"phrase '{next(iter(hits))}'"
    flat = f" {phrase_key(sentence)} "
    plain = {k for k in phrases if len(k) >= 4 and f" {k} " in flat}
    if len(plain) == 1 and not hits:
        return f"phrase '{next(iter(plain))}'"
    nouns = [topic for topic, rx in _NOUNS if rx.search(sentence)]
    if len(nouns) > 1 and LENGTH in nouns:
        nouns.remove(LENGTH)  # "long" and "length" are in many sentences about something more specific
    if PARAGRAPHS in nouns and SENTENCES in nouns:
        nouns.remove(SENTENCES)  # "paragraphs of two or three sentences": sentences are the unit of the limit
    if len(nouns) == 1:
        return nouns[0]
    if (
        not nouns
        and not quoted
        and draft
        and _PRONOUN.search(sentence)
        and _ABOUT_A_WORD.search(sentence)
        and release_language(sentence)
    ):
        dflat = f" {phrase_key(draft)} "
        used = {k for k in phrases if len(k) >= 4 and f" {k} " in dflat}
        if len(used) == 1:
            return f"phrase '{next(iter(used))}'"
    return None


PARAGRAPH_RE = re.compile(r"\bparagraphs?\b", re.I)
COUNT_NOUNS: list[tuple[str, re.Pattern[str]]] = [
    ("hashtags", re.compile(r"\bhashtags?\b", re.I)),
    ("emojis", re.compile(r"\b(?:emojis?|emoticons?)\b", re.I)),
    ("exclamation marks", re.compile(r"\bexclamation\s+(?:marks?|points?)\b", re.I)),
    ("bullets", re.compile(r"\bbullet(?:s|\s+points?)?\b", re.I)),
    ("words", re.compile(r"\bwords?\b", re.I)),
]


def first_noun_topic(sentence: str) -> str | None:
    """The topic of the first topic noun in a sentence that names several (used only when a sentence is filed by its
    words because no rule could be read from it safely)."""
    hits = [(m.start(), topic) for topic, rx in _NOUNS if (m := rx.search(sentence))]
    return min(hits)[1] if hits else None


_NUMBER_UNIT = re.compile(
    r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|twenty|fifty|hundred)\s+(?:\w+\s+){0,2}"
    r"(?:words?|sentences?|characters?|hashtags?|emojis?|bullets?|paragraphs?|lines?)\b",
    re.I,
)


def names_a_topic(sentence: str) -> bool:
    """True when a sentence says what it is about: a topic noun, a quoted phrase or a number with a unit."""
    return bool(
        any(rx.search(sentence) for _, rx in _NOUNS) or QUOTE_RE.search(sentence) or _NUMBER_UNIT.search(sentence)
    )


def order_of(topic: str) -> tuple[int, str]:
    if topic in TOPIC_ORDER:
        return (TOPIC_ORDER.index(topic), "")
    if topic.startswith("phrase "):
        return (len(TOPIC_ORDER), topic)
    if topic == TONE:
        return (len(TOPIC_ORDER) + 1, "")
    if topic == UNSORTED:
        return (len(TOPIC_ORDER) + 3, "")
    return (len(TOPIC_ORDER) + 2, topic)


def axis_value(text: str) -> tuple[str, str] | None:
    """(axis, value) for a rule that sets a sign-off, greeting, spelling variant or formality; else None."""
    got = structured_rules(text)
    if len(got) == 1 and got[0].kind in ("signoff", "greeting", "spelling"):
        return got[0].kind, " ".join(got[0].value.lower().split())
    ck = conflict_key(text)
    if ck and ck[0] == "formality":
        return ck
    return None
