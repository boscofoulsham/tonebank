"""A guess at what a sentence is about, from topic words in it. Only a hint written beside a line of candidates.md;
nothing is filed, ordered or judged by it."""

from __future__ import annotations

import re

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


def topic_guess(sentence: str) -> str:
    """The one topic a sentence names with a topic word, or "" when it names none or several."""
    nouns = [topic for topic, rx in _NOUNS if rx.search(sentence)]
    if len(nouns) > 1 and LENGTH in nouns:
        nouns.remove(LENGTH)  # "long" and "length" are in many sentences about something more specific
    if PARAGRAPHS in nouns and SENTENCES in nouns:
        nouns.remove(SENTENCES)  # "paragraphs of two or three sentences": sentences are the unit of the limit
    return nouns[0] if len(nouns) == 1 else ""
