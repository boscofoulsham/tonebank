"""A rule that may have been taken back: tonebank fails closed.

People take rules back in endless ways ("the ban on 'briny' is over", "'bespoke' doesn't bother me any more",
"hashtags are no problem now", "I've made my peace with 'curated'"). Listing the wordings is a race that cannot be
won, so the policy does not try to read them all:

- A sentence that names a ruled term (a banned word, a limit's thing) together with release-type language ("no
  longer", "any more", "over", "lifted", "fine", "ok", "allowed", "can use", "free to", "go ahead", "bother", "mind",
  "no problem", "banned" or "avoid" with a negation, ...) is never support for that rule, whatever else it says.
- When the sentence clearly retires the rule (`rulekinds.lift_rule` reads it, and a later chat dates it), the rule is
  superseded as usual (`recency`).
- Otherwise the rule is held: unticked, not built, and listed under "Conflicts to resolve" with the sentence and its
  date. A rule is pre-ticked only when every later sentence that mentions its term is a clear reaffirmation.

A clear reaffirmation is an imperative that prohibits ("never use 'X'", "don't say X any more", "stop using X"), or a
negated approval ("X is not ok", "you can't use X"): none of those reads as release.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .rulekinds import QUOTE_RE, Structured, canon_unit, lift_rule, strip_fillers, structured_rules, suspends
from .termclash import _words, phrase_in, term_use

# The kinds of rule that are about a term: a banned phrase, a replaced word, a required phrase, an opener, a limit.
TERM_KINDS = ("ban", "replace", "use", "opener", "limit")

_VERBS = (
    r"(?:use|using|say|saying|write|writing|put|putting|include|including|mention|mentioning|type|typing|"
    r"open|opening|start|starting|end|ending|sign|call|calling|go|going|be|being|bring|bringing|show|showing)"
)
# "never use 'X' any more", "don't say X again", "never say 'no problem'": a prohibition. Its object (the rest of the
# clause) and its tail ("any more", "again", "now") are part of it, so words inside a banned phrase never read as release.
_DIRECTIVE = re.compile(
    rf"\b(?:never|don'?t|do\s+not|dont|stop|quit|cease|avoid|no\s+more|cut\s+out)\s+(?:ever\s+|again\s+)?(?:to\s+)?{_VERBS}\b"
    r"[^.;!?,]*(?:,\s*(?:'[^']*'|\"[^\"]*\"|\u2018[^\u2019]*\u2019|\u201c[^\u201d]*\u201d)[^.;!?,]*)*"
    r"(?:\s*,?\s*(?:and\s+)?(?:any\s?more|again|now|from\s+now\s+on|ever|from\s+here\s+on|going\s+forward))?",
    re.I,
)
# "not ok", "isn't allowed", "you can't use": a refusal, the opposite of release
_REFUSAL = re.compile(
    r"\b(?:(?:not|isn'?t|aren'?t|wasn'?t|never|hardly|far\s+from|no\s+longer)\s+(?:\w+\s+)?"
    r"(?:fine|ok|okay|alright|all\s+right|allowed|permitted|acceptable|welcome|on|good|cool|appropriate|right)|"
    r"can'?t|cannot|can\s+not|may\s+not|mustn'?t|must\s+not|shouldn'?t|should\s+not|won'?t|not\s+to\s+be\s+used)\b",
    re.I,
)
_STANDING_WORD = re.compile(
    r"\b(?:any\s?more|no\s+longer|from\s+now\s+on|going\s+forward|ever\s+again|for\s+good|now|again|these\s+days|nowadays)\b",
    re.I,
)
_STANDING_LIFT = re.compile(r"\b(?:from\s+now\s+on|going\s+forward|any\s?more|no\s+longer|for\s+good)\b", re.I)
_REASON_TAIL = re.compile(r"\b(?:any\s?more|no\s+longer)\b", re.I)
_IN_MIND = re.compile(r"\b(?:keep|bear|have|had|put|kept|bearing|keeping)\s+(?:\w+\s+)?in\s+mind\b", re.I)
_NEG = r"(?:no|not|n'?t|never|nor|without|longer|neither|hardly)"
_NEGATED = re.compile(rf"\b{_NEG}\b|n't\b", re.I)

# Soft release cues: they also open ordinary replacements ("Instead of 'customers', you can say 'patrons'").
_SOFT = re.compile(
    r"\b(?:you\s+(?:can|may|could|might)\b|(?:can|may)\s+(?:now\s+)?(?:use|say|write|have|put|include|mention)\b|(?:can|may)\s+be\s+(?:used|said|written|included|mentioned|put)\b|"
    r"free\s+to|feel\s+free|go(?:ing)?\s+ahead|happy\s+(?:for|with|to|about)|up\s+to\s+you|your\s+call|whatever|"
    r"exceptions?)\b",
    re.I,
)
# Strong release cues, whatever else the sentence says.
_ALWAYS = re.compile(
    r"\b(?:no\s+longer|any\s?more|lift(?:ed|ing|s)?|bother(?:s|ed|ing)?|"
    r"knock\s+yourself\s+out|be\s+my\s+guest|"
    r"back\s+on\s+(?:the\s+)?(?:menu|table|list|cards)|peace\s+with|(?:change[ds]?|changing)\s+(?:of\s+)?(?:my\s+)?mind|"
    r"change\s+of\s+heart|reconsider(?:ed|ing|s)?|relax(?:ed|ing|es)?|loosen(?:ed|ing)?|soften(?:ed|ing)?|"
    r"forget(?:ting)?\s+(?:what|the|about|it|that|my|this|all)|forgot(?:ten)?\s+about|"
    r"(?:scrap(?:ped|ping)?|drop(?:ped|ping)?|cancel(?:led|ling)?|withdr(?:aw|awn|ew)|undo|overrid(?:e|den|ing)|retract(?:ed|ing)?|"
    r"revok(?:e|ed|ing)|rescind(?:ed)?)\s+(?:the|that|this|my|it)\s+(?:\w+\s+)?(?:ban|rule|limit|cap|restriction)s?|"
    r"revok(?:e|ed|ing)|withdr(?:awn|ew)|undone|un-?ban(?:ned)?|rescind(?:ed)?|waive[ds]?|"
    r"allow(?:ed|s|ing)?|permit(?:ted|s)?|permission|acceptable|permissible|"
    r"(?:is|are|was|were|am|i'?m|it'?s|we'?re|that'?s|this\s+is)\s+(?:now\s+|all\s+|finally\s+|well\s+and\s+truly\s+)?over|"
    r"over\s+(?:it|that|the\s+whole)|get(?:ting)?\s+over|got\s+over|"
    r"(?:fine|ok|okay|alright|all\s+right|good|great|cool|welcome|back)\s+(?:now|again|these\s+days|nowadays)|"
    r"(?:is|are)\s+(?:back|welcome)|come\s+back|bring\s+(?:it|them)\s+back|"
    r"fine\s+by\s+me|ok\s+by\s+me|too\s+(?:strict|harsh|fussy|picky|precious)|was\s+(?:wrong|silly|hasty))\b",
    re.I,
)
# Release only with a negation somewhere ("no problem", "isn't an issue", "not banned", "no need to avoid").
_GATED = re.compile(
    r"\b(?:problem|issue|matter|big\s+deal|harm|worry|worries|care|objection|need\s+to|have\s+to|bad|wrong|"
    r"banned|ban|bans|banning|avoid(?:ed|ing|s)?|rules?|forbidden|prohibited|restriction|limit|cap|apply|applies)\b",
    re.I,
)
# Approval words alone: "briny is fine", "ok to use": release unless refused (see _REFUSAL).
_APPROVAL = re.compile(r"\b(?:fine|ok|okay|o\.k\.|alright|all\s+right|acceptable|kosher|legit|permissible)\b", re.I)
# "I don't mind", "never mind", "do you mind": a ban phrase such as "peace of mind" is not one
_MIND = re.compile(
    r"\b(?:(?:don'?t|doesn'?t|didn'?t|do\s+not|does\s+not|did\s+not|wouldn'?t|won'?t|not|never|no\s+longer|i'?d|would)\s+"
    r"(?:\w+\s+)?minds?\b|minds?\s+(?:if|me|us)\b|mind(?:ed)?\s+(?:it|them|that)\b)",
    re.I,
)
_STOP_WORRYING = re.compile(r"\bstop\s+(?:avoiding|banning|worrying|minding|caring|fretting)\b", re.I)


def release_language(sentence: str, soft: bool = True) -> bool:
    """True when a sentence carries release-type language: it may take a rule back, or loosen it. Deliberately wide:
    a false positive only holds a rule for review, a false negative would build a rule the user dropped. With
    `soft` False the cues that also open an ordinary replacement ("you can say ...") are not counted."""
    s = strip_fillers(" ".join(sentence.split()))  # "okay so ...", "right, ..." open a sentence; they approve nothing
    if not s:
        return False
    s = _IN_MIND.sub(" ", s)
    prohibition = _DIRECTIVE.search(s) is not None
    s = _DIRECTIVE.sub(" ", s)  # "never use 'X' any more" is a prohibition, not a release; neither is its object
    if prohibition:  # "never say delighted, it means nothing any more": the rest of the sentence is its reason
        s = _REASON_TAIL.sub(" ", s)
    plain = QUOTE_RE.sub(lambda m: " " + m.group(0).strip("'\"\u2018\u2019\u201c\u201d") + " ", s)
    if _STOP_WORRYING.search(plain):
        return True
    cleaned = _REFUSAL.sub(" ", plain)
    if _ALWAYS.search(cleaned) or _MIND.search(cleaned) or (soft and _SOFT.search(cleaned)):
        return True
    if _APPROVAL.search(cleaned):
        return True
    return bool(_GATED.search(cleaned) and _NEGATED.search(cleaned))


# The things a limit counts, as the nouns that name them in a sentence ("the word limit", "hashtags", "emojis").
_UNIT_NOUNS: dict[str, re.Pattern[str]] = {
    "words": re.compile(r"\b(?:words?|wordy|long|short|length)\b", re.I),
    "characters": re.compile(r"\b(?:characters?|chars?)\b", re.I),
    "sentences": re.compile(r"\bsentences?\b", re.I),
    "emojis": re.compile(r"\b(?:emojis?|emoticons?|smileys?)\b|[\U0001F300-\U0001FAFF]", re.I),
    "hashtags": re.compile(r"\b(?:hashtags?|tags?)\b|#", re.I),
    "exclamation marks": re.compile(r"\b(?:exclamations?|exclaim\w*)\b|!", re.I),
    "bullets": re.compile(r"\b(?:bullets?|bullet\s+points?)\b", re.I),
}
# What a sentence says when it is about a limit's thing, in words only: "!" or an emoji typed into a sentence, "too long"
# and "us" are not about a rule.
_MENTION_NOUNS: dict[str, re.Pattern[str]] = {
    "words": re.compile(
        r"\b(?:words|word(?:y|iness)|word\s+(?:count|limit|cap)s?|(?<!sentence\s)length|as\s+(?:long|short)\s+as|any\s+length|however\s+(?:long|short))\b",
        re.I,
    ),
    "characters": re.compile(r"\b(?:characters?|chars?)\b", re.I),
    "sentences": re.compile(r"\bsentences?\b", re.I),
    "sentence-words": re.compile(r"\bsentences?\b", re.I),
    "subjects": re.compile(r"\bsubjects?\b", re.I),
    "lines": re.compile(r"\blines?\b", re.I),
    "paragraphs": re.compile(r"\bparagraphs?\b", re.I),
    "ellipses": re.compile(r"\b(?:ellips\w+|dots)\b", re.I),
    "emojis": re.compile(r"\b(?:emojis?|emoticons?|smileys?)\b", re.I),
    "hashtags": re.compile(r"\b(?:hashtags?|tags)\b", re.I),
    "exclamation marks": re.compile(r"\b(?:exclamations?|exclaim\w*|bangs?)\b", re.I),
    "bullets": re.compile(r"\b(?:bullets?|bullet\s+points?)\b", re.I),
}
_GENERIC_LIMIT = re.compile(r"\b(?:limit|limits|cap|maximum|max|ceiling)\b", re.I)


def without_terms(sentence: str, rules: list[Structured]) -> str:
    """The sentence with the phrases its rules are about taken out: a ban on "no worries" or "peace of mind" is not a
    release because the phrase holds "no" or "mind"."""
    out = sentence
    for r in rules:
        for term in re.split(r">", r.value) if r.kind == "replace" else [r.value.partition(":")[2] or r.value]:
            if len(term.strip()) > 2:
                out = re.sub(re.escape(term.strip()), " TERM ", out, flags=re.I)
    return out


_PRONOUN = re.compile(r"\b(?:it|that|this\s+one|that\s+one|those|these|them|the\s+word)\b", re.I)


_PERMISSION = re.compile(
    r"\b(?:you\s+(?:can|may|could)|feel\s+free|go\s+ahead|whenever|as\s+(?:you\s+)?(?:like|please|want)|if\s+you\s+like|"
    r"(?:is|are|it's|that's)\s+(?:fine|ok|okay|allowed|good|welcome|alright)|use\s+(?:it|that|them|those|this)|"
    r"say\s+(?:it|that|them)|can\s+(?:go|stay)|forget\s+(?:it|that))\b",
    re.I,
)


_FIRST_MESSAGE_CUE = re.compile(
    r"\b(?:warmed|reprieve|back\s+in|bring\s+(?:it\s+|them\s+)?back|come\s+round|won\s+me\s+over|grown\s+on\s+me|"
    r"stopped\s+caring|relax\w*|bother|reinstat\w+|unban\w*|reinstate|dropped)\b",
    re.I,
)


def take_back_cue(sentence: str) -> bool:
    """The first message of a chat is the task and names its topic; only a sentence that sounds like a take-back
    (release-type language, a permission, a clear lift or one of these cues) is read as an instruction there."""
    return bool(
        release_language(sentence)
        or _PERMISSION.search(sentence)
        or _FIRST_MESSAGE_CUE.search(sentence)
        or clear_lift(sentence)
    )


@dataclass
class Release:
    """One sentence a user wrote that carries release-type language."""

    conv_id: str
    date: str  # YYYY-MM-DD or ""
    scope: str
    text: str
    flat: str = ""
    prev: str = ""  # the draft the sentence answered (it settles bare shapes such as "guides not instructors")

    first_message: bool = (
        False  # said in the first message of a chat (the task): it may state a rule, not only lift one
    )
    lead: str = ""  # for a window of sentences: its first sentence (the one that has to name the rule)
    pronoun: bool = False  # release language and a pronoun ("use it whenever you like now"): it names the draft's word

    def __post_init__(self) -> None:
        self.flat = " " + " ".join(_words(self.text)) + " "
        self.pronoun = bool(_PRONOUN.search(self.text)) and (
            release_language(self.text) or bool(_PERMISSION.search(self.text))
        )


def ruled_terms(rule_text: str) -> tuple[list[str], str]:
    """(banned phrases, limit unit) a rule is about: a ban's phrases or a replacement's old word; or the thing a
    limit counts. Either may be empty."""
    banned = list(term_use(rule_text)[0])
    unit = ""
    for r in structured_rules(rule_text):
        if r.kind == "limit" and r.group.startswith("limit:") and r.value != "none":
            unit = canon_unit(r.group.split(":", 1)[1])
    return banned, unit


def mentions_term(sentence: str, banned: list[str], unit: str) -> bool:
    """Does the sentence name one of the banned phrases (whole words) or what the limit counts? A sentence about
    "the limit" with no noun names every limit; one that names another noun names that one only."""
    if any(phrase_in(sentence, p) for p in banned if len(p.strip()) > 2):
        return True
    if not unit:
        return False
    named = {u for u, rx in _UNIT_NOUNS.items() if rx.search(sentence)}
    if named:
        return unit in named
    return bool(_GENERIC_LIMIT.search(sentence))


_SMALL = {
    w: n
    for n, w in enumerate(
        [
            "zero",
            "one",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "eleven",
            "twelve",
            "thirteen",
            "fourteen",
            "fifteen",
            "sixteen",
            "seventeen",
            "eighteen",
            "nineteen",
            "twenty",
        ]
    )
}
_TENS = {
    w: 10 * n
    for n, w in enumerate(["x", "x", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"])
}


def _digits(text: str) -> str:
    """Spelled-out numbers as digits ("sixty", "forty five", "two"), so "two at most" restates a limit of 2."""

    def repl(m: re.Match[str]) -> str:
        t, u = m.group("t"), m.group("u")
        if t:
            return str(_TENS[t.lower()] + (_SMALL[u.lower()] if u else 0))
        return str(_SMALL[m.group("w").lower()])

    pat = re.compile(
        r"\b(?:(?P<t>"
        + "|".join(k for k in _TENS if k != "x")
        + r")(?:[\s-]+(?P<u>one|two|three|four|five|six|seven|eight|nine))?"
        r"|(?P<w>" + "|".join(_SMALL) + r"))\b",
        re.I,
    )
    return pat.sub(repl, text)


def restates_limit(sentence: str, rule_text: str) -> bool:
    """ "80 words is fine", "two at most": a sentence that gives the limit's own number is the rule, not a release."""
    flat = _digits(sentence)
    for r in structured_rules(rule_text):
        if r.kind == "limit" and r.value.isdigit() and re.search(rf"(?<![\d.]){re.escape(r.value)}(?![\d.])", flat):
            return True
    return False


# What makes a suspension a one-off: it names the draft, the moment or the recipient ("no need" alone is a release).
_ONE_DRAFT = re.compile(
    r"\b(?:this|here|today|tonight|once|one[- ]off|for\s+(?:now|the\s+moment)|just\s+for|on\s+this|in\s+this|"
    r"for\s+(?:my|a|an|the)\s+\w+|it'?s\s+(?:a|an|going|for)|it\s+is\s+(?:a|an|going|for))\b",
    re.I,
)


_THIS_ONE = re.compile(
    r"\b(?:here|this\s+(?:one|time|once|email|post|piece|message|note|text|draft|reply|card|caption|round)|for\s+now|"
    r"just\s+for|just\s+this|on\s+this\s+one)\b",
    re.I,
)


def one_off(sentence: str) -> bool:
    """A sentence that applies to one draft only ("this time it's fine to ...", "this one can be more relaxed") takes
    nothing back. "No need to avoid X any more" is a release, so a sentence with a standing word is never a one-off,
    and a bare "no need" with nothing naming the draft is not one either."""
    if _STANDING_WORD.search(sentence):
        return False
    return bool(_THIS_ONE.search(sentence) or (suspends(sentence) and _ONE_DRAFT.search(sentence)))


def clear_lift(sentence: str) -> bool:
    """A sentence `lift_rule` reads: the rule is retired by it, in a form recency resolves."""
    return bool(lift_rule(" ".join(sentence.split())))


_FORMALITY_AXIS = re.compile(
    r"\b(?:formal\w*|informal\w*|casual\w*|stiff\w*|stuffy|relaxed(?!\s+(?:about|with|on|over)\b)|chatty|friendlier|tone|register|polished)\b",
    re.I,
)
_FORMALITY_RULE = re.compile(
    r"^(?:a\s+bit\s+|more\s+|less\s+|much\s+)?(?:casual|relaxed|chatty|friendly|warm|formal|polished)\b|"
    r"\b(?:keep|make|write|sound|be|stay|go|sounds?)\s+(?:it\s+)?(?:a\s+bit\s+|more\s+|less\s+|very\s+|super\s+|really\s+)?(?:formal|informal|casual|relaxed|chatty|stiff|friendly|warm|polished|professional)\b|"
    r"\b(?:more|less|too|bit|little|slightly|much|so|very|far)\s+(?:formal|informal|casual|stiff|stuffy|relaxed|chatty)\b|"
    r"\b(?:formal|casual|informal)\s+(?:tone|register)\b|\bavoid\s+being\s+too\s+(?:formal|informal|casual|stiff|stuffy|relaxed|chatty|familiar|corporate|salesy|pushy)\b",
    re.I,
)
_SPELLING_AXIS = re.compile(r"\b(?:spell\w*|british|american|colou?rs?|favou?rs?|(?-i:UK|US|USA))\b", re.I)
_PERSON_AXIS = re.compile(
    r"\bfirst\s+person\b|\bperson\b|\bpronouns?\b|\bsingular\b|\bplural\b|\b(?:i|we)\s*(?:/|or|and|vs\.?|versus)\s*(?:i|we)\b|['\"\u2018\u201c](?:i|we)['\"\u2019\u201d]|\b(?:i,?\s+not\s+we|we,?\s+not\s+i)\b",
    re.I,
)
# The start of a plain prohibition: "never use X", "don't say X any more", "no X", "still no X", "stop using X".
_REAFFIRM_START = re.compile(
    r"^(?:(?:still|and|also|please|ok|okay|yes|right|so|now)[\s,]+)*"
    r"(?:(?:never|don'?t|do\s+not|dont|stop|quit|avoid|cut\s+out)\s+(?:ever\s+|again\s+)?(?:to\s+)?"
    rf"{_VERBS}\b|avoid\s+(?!being\b|having\b|worrying\b)|(?:avoiding|steering\s+clear\s+of|staying\s+away\s+from)\s+['\"\u2018\u201c\w]|(?:no|never)\s+(?!longer\b|more\b|need\b|problem\b|worries\b|matter\b|issue\b|bother\b)|"
    r"ban\s+(?:the\s+)?(?:word\s+|phrase\s+)?['\"\u2018\u201c\w])",
    re.I,
)
_UNDOES = re.compile(
    r"\b(?:back|dead|gone|over|lifted|off|out\s+of\s+date|expired|axe\w*|obsolete|void|moot|redundant|irrelevant)\b",
    re.I,
)


@dataclass
class Axis:
    """What a rule is about, so that a later sentence can be tested for naming it: whole-word phrases (a ban, a
    replacement, a requirement), a noun pattern (what a limit counts, formality, spelling, person), and the group
    that two rules about the same thing share (a different value in it is a change `recency` resolves)."""

    phrases: list[str]
    noun: re.Pattern[str] | None = None
    group: str = ""
    generic: bool = False


def axis_of(rule_text: str) -> Axis | None:
    """The axis of a rule, or None for a rule with none (a sign-off, a greeting, an opener: `recency` handles them)."""
    parsed = structured_rules(rule_text)
    if any(r.kind in ("signoff", "greeting", "opener") for r in parsed):
        return None  # a sign-off, greeting or opener is replaced by a newer value: `recency` handles it
    banned = (
        [p for p in dict.fromkeys(term_use(rule_text)[0]) if len(p.strip()) > 2]  # words it forbids
        if any(r.kind in ("ban", "replace") for r in parsed)
        else []
    )
    for r in parsed:
        if r.kind == "limit" and r.group.startswith("limit:"):
            unit = canon_unit(r.group.split(":", 1)[1])
            return Axis(banned, _MENTION_NOUNS.get(unit), f"limit:{unit}", True)
        if r.kind == "format":
            unit = canon_unit(r.value)
            if unit in _MENTION_NOUNS:
                return Axis(banned, _MENTION_NOUNS[unit], f"limit:{unit}", False)
            return Axis([r.value, *banned], None, "format:" + r.value)
        if r.kind == "spelling":
            return Axis(banned, _SPELLING_AXIS, "spelling")
        if r.kind == "person":
            return Axis(banned, _PERSON_AXIS, "person")
    if banned:
        return Axis(banned, None, "")
    if _FORMALITY_RULE.search(rule_text):
        return Axis([], _FORMALITY_AXIS, "formality")
    return None


def mentions_axis(r: Release, axis: Axis) -> bool:
    if any(" " + " ".join(_words(p)) + " " in r.flat for p in axis.phrases):
        return True
    if r.pronoun and r.prev and any(phrase_in(r.prev, p) for p in axis.phrases if len(p.strip()) > 2):
        return True  # "Use it whenever you like now.", said to a draft that holds the banned word
    if axis.noun is None:
        return False
    if axis.noun.search(r.text):
        return True
    if axis.generic:  # "the cap can go": names the limit without naming its noun
        named = any(rx.search(r.text) for rx in _MENTION_NOUNS.values())
        return not named and bool(_GENERIC_LIMIT.search(re.sub(r"off[\s-]+limits", " ", r.text, flags=re.I)))
    return False


_PROHIBITED = (
    r"(?:(?:is|are|remains?|stays?)\s+)?(?:still\s+)?(?:banned|forbidden|prohibited|off\s+limits|a\s+no(?:[- ]no)?(?:\s+from\s+me(?:\s+too)?)?|"
    r"not\s+(?:ok|okay|allowed|good|on|wanted|fine|acceptable|permitted|welcome))"
)
# A negated release word keeps the ban in force: "that ban is not over", "it hasn't been lifted", "never was allowed".
_NEGATED_UNDOES = re.compile(
    r"(?:\bnot|n['\u2019]t)\s+(?:yet\s+|been\s+|really\s+|at\s+all\s+)*"
    r"(?:back|dead|gone|over|lifted|off|expired|obsolete|void|moot)\b",
    re.I,
)
# A closing clause that says the ban is still on: ", that ban is not over", ", it hasn't been lifted".
_TAIL_IN_FORCE = re.compile(
    r"[,;]?\s*(?:and\s+)?(?:that|the|this|it)(?:\s+(?:ban|rule|restriction))?\s+"
    r"(?:is\s+not|isn['\u2019]?t|has\s+not|hasn['\u2019]?t)\s+(?:yet\s+|been\s+)*(?:over|lifted|expired|gone)\b",
    re.I,
)
# "Don't think 'X' is allowed now, it never was": the ban never lapsed.
_NEVER_WAS = re.compile(
    r"^(?:no[,.]?\s+)?(?:i\s+)?(?:don['\u2019]?t|do\s+not)\s+think\s+(?:that\s+)?{q}\s+(?:is|was)\s+"
    r"(?:allowed|ok|okay|fine|permitted)(?:\s+(?:now|again|any\s*more))?[,;]?\s+(?:it|that)\s+never\s+(?:was|has\s+been)\b",
    re.I,
)
# "My view on 'X' hasn't changed", "I'm not lifting the 'X' ban": the rule is named and said to stand.
_STANDS = re.compile(
    r"^(?:my\s+)?(?:view|position|stance|rule|thinking|opinion|take|ban)\s+(?:on|about|against)\s+(?:using\s+)?{q}\s+"
    r"(?:hasn['\u2019]?t|has\s+not)\s+changed\b|"
    r"^i(?:['\u2019]?m|\s+am)\s+not\s+(?:lifting|dropping|removing|relaxing|ending|reversing)\s+(?:the\s+)?"
    r"(?:ban\s+(?:on|about|against)\s+(?:using\s+)?{q}|{q}\s+(?:ban|rule|restriction))",
    re.I,
)
# "No, the ban on 'X' hasn't been lifted": the rule is named and said to be in force.
_IN_FORCE = re.compile(
    r"^(?:no[,.]?\s+|and\s+|still\s+)?(?:the\s+)?(?:ban|rule|restriction)\s+(?:on|about|against|for)\s+(?:using\s+)?{q}\s+"
    r"(?:hasn['\u2019]?t\s+been\s+lifted|has\s+not\s+been\s+lifted|is\s+not\s+over|isn['\u2019]?t\s+over|"
    r"(?:still\s+)?(?:stands|applies|holds)|is\s+still\s+(?:on|in\s+force|in\s+place))\b",
    re.I,
)


def reaffirms_term(sentence: str, phrases: list[str]) -> bool:
    """Two narrow shapes that prohibit a phrase without a leading "never": a negation right before it ("backers
    not supporters", "no jargon") and the phrase as the subject of a short refusal ("'X' is still banned", "X - banned",
    "X is a no from me"). Release-type language anywhere in the sentence spoils both."""
    s = " ".join(sentence.split())
    for p in phrases:
        w = re.sub(r"[-\u2010-\u2015]", " ", p.lower()).strip()
        q = r"['\"\u2018\u201c]?" + re.escape(w) + r"['\"\u2019\u201d]?"
        flat0 = re.sub(r"[-\u2010-\u2015]", " ", s.lower())
        for shape in (_NEVER_WAS, _IN_FORCE, _STANDS):
            m = re.match(shape.pattern.replace("{q}", q), flat0, re.I) if w else None
            if m and not release_language(flat0[m.end() :]) and len(s.split()) <= 14:
                return True
    h = _hide_terms(s, phrases)
    if len(s.split()) > 14 or release_language(h) or _UNDOES.search(re.sub(r"off\s+limits", " ", h, flags=re.I)):
        return False
    flat = re.sub(r"[-\u2010-\u2015]", " ", s.lower())
    for p in phrases:
        w = re.sub(r"[-\u2010-\u2015]", " ", p.lower()).strip()
        if not w:
            continue
        q = re.escape(w)
        if re.search(rf"\b(?:not|no|never|without)\s+(?:the\s+|any\s+|more\s+)?['\"\u2018\u201c]?{q}\b", flat):
            return True
        if re.search(
            rf"^(?:and\s+|also\s+)?['\"\u2018\u201c]?{q}['\"\u2019\u201d]?\s*[-,:\u2013\u2014]?\s*{_PROHIBITED}\b", flat
        ):
            return True
    return False


_TOO_MANY = re.compile(r"\btoo\s+(?:many|much|long|short|few)\b", re.I)


def quotes_draft(sentence: str, prev: str, axis: Axis) -> bool:
    """ "lol 'delve into my day'??": a quoted piece of the draft, with the banned phrase in it, said with a question or
    exclamation mark and no praise or release: the user is calling the draft out."""
    if not (axis.phrases and prev and re.search(r"[?!]\s*$", sentence)) or release_language(sentence):
        return False
    if re.search(
        r"\b(?:like|love|loved|lovely|great|nice|good|perfect|brilliant|keep|stay|works?|fine|ok|okay)\b",
        sentence,
        re.I,
    ):
        return False
    for m in QUOTE_RE.finditer(sentence):
        q = " ".join(next(g for g in m.groups() if g).split())
        if len(q.split()) >= 2 and q.lower() in prev.lower() and any(phrase_in(q, p) for p in axis.phrases):
            return True
    return False


def complains(sentence: str, axis: Axis) -> bool:
    """ "Too many emojis": a complaint about a limited thing asks for less of it, which is the rule again."""
    return bool(axis.group.startswith("limit:") and _TOO_MANY.search(sentence) and not release_language(sentence))


def _hide_terms(sentence: str, phrases: list[str] | None) -> str:
    """The ruled phrases replaced by a placeholder: "over the moon" is not release language because it holds "over"."""
    out = " ".join(sentence.split())
    own = [t for r in structured_rules(out) if r.kind == "ban" for t in term_use(r.text)[0]]  # the sentence's own bans
    for p in sorted([*(phrases or []), *own], key=len, reverse=True):
        if len(p.strip()) > 2:
            out = re.sub(rf"(?<![\w-]){re.escape(p.strip())}(?![\w-])", " TERM ", out, flags=re.I)
    return out


def is_reaffirmation(sentence: str, phrases: list[str] | None = None) -> bool:
    """A plain prohibition: it starts with never, don't, no, stop, avoid, ban (or "still no") and carries no
    release-type language once the prohibition itself is set aside. Anything else that names a ruled thing is not
    a reaffirmation, whatever its wording."""
    s = strip_fillers(_hide_terms(sentence, phrases))
    m = _REAFFIRM_START.match(s)
    if m is None:
        return False
    s = _TAIL_IN_FORCE.sub(" ", s)
    first = _NEGATED_UNDOES.sub(" ", re.split(r"[.;!?]", s)[0])
    return not (
        release_language(_NEGATED_UNDOES.sub(" ", s)) or _UNDOES.search(first) or _NEGATED_PROHIBITION.search(first)
    )


_NEGATED_PROHIBITION = re.compile(r"\b(?:don'?t|do\s+not|never)\s+(?:need|have)\s+to\b|\bno\s+need\b", re.I)


_META = re.compile(r"\b(?:rules?|bans?|limits?|caps?|restrictions?|polic(?:y|ies)|thing)\b", re.I)


def same_axis_rule(sentence: str, axis: Axis, prev: str = "") -> bool:
    """The sentence states a rule on the same axis (the same phrase banned, the same kind of limit, spelling,
    person or formality): it is a restatement or a newer value, which `recency` weighs, not a mention to hold on.
    A sentence that talks about the rule itself ("the X ban is dead"), or has release-type language, is not one."""
    flat = " ".join(sentence.split())
    hidden = _hide_terms(flat, axis.phrases)
    if _UNDOES.search(hidden) or _META.search(hidden):
        return False
    parsed = structured_rules(flat, False, prev)
    if not parsed:  # "spelling is american again - centre, not center.": the rule may be one piece of the sentence
        for piece in re.split(r"\s+[-\u2013\u2014]\s+|;\s+", flat):
            if piece != flat:
                parsed += structured_rules(piece, False, prev)
    if not parsed or any(r.kind == "lift" or r.value == "none" for r in parsed):
        return axis.group == "formality" and bool(_FORMALITY_RULE.search(flat)) and not release_language(flat)
    if release_language(without_terms(hidden, parsed)):
        return False
    for r2 in parsed:
        if r2.kind in ("ban", "replace", "use") and axis.phrases:
            used = [*term_use(r2.text)[0], *term_use(r2.text)[1]]
            if any(phrase_in(u, p) or phrase_in(p, u) for u in used for p in axis.phrases):
                return True
        if (
            r2.kind == "limit"
            and r2.group.startswith("limit:")
            and axis.group == f"limit:{canon_unit(r2.group.split(':', 1)[1])}"
        ):
            return True
        if r2.kind == "format" and axis.group in (f"limit:{canon_unit(r2.value)}", "format:" + r2.value):
            return True
        if r2.kind in ("spelling", "person") and axis.group == r2.kind:
            return True
    return axis.group == "formality" and bool(_FORMALITY_RULE.search(flat))


def other_axis_rule(sentence: str, axis: Axis, prev: str = "") -> bool:
    """The sentence states a limit on another axis ("Sentences under 20 words" beside a word limit): it names words,
    but it is a different rule."""
    if not axis.group:
        return False
    parsed = structured_rules(" ".join(sentence.split()), False, prev)
    if parsed and all(r.kind in ("ban", "replace") for r in parsed) and not release_language(sentence):
        return True  # "words I can't stand: 'pamper', 'curated'": it names bans, and "words" is not the limit
    if not axis.group.startswith("limit:"):
        return False
    for r2 in structured_rules(" ".join(sentence.split()), False, prev):
        g = (
            f"limit:{canon_unit(r2.group.split(':', 1)[1])}"
            if r2.kind == "limit" and r2.group.startswith("limit:")
            else ""
        )
        if g and g != axis.group:
            return True
    return False


def contested_by(rule_text: str, first: str, last: str, releases: list[Release]) -> list[Release]:
    """Fail closed. After a rule is stated, every later instruction sentence that names its term (a banned phrase) or
    its axis (what a limit counts, formality, spelling, person) keeps the rule only if it is a reaffirmation (a plain
    prohibition), states a rule on that axis (a restatement or a newer value, weighed by `recency`) or applies to one
    draft only. Anything else holds the rule, whatever its wording. A sentence that a later chat uses to retire the
    rule in a clear form is left to `recency`. Undated sentences count."""
    axis = axis_of(rule_text)
    if axis is None:
        return []
    out: list[Release] = []
    lifters = {
        r.conv_id
        for r in releases
        if axis.phrases and not axis.group and not r.lead and mentions_axis(r, axis) and clear_lift(r.text)
        if r.date and last and r.date > last
    }
    for r in releases:
        if r.date and last and r.date < last:
            continue
        if r.first_message and r.date and last and r.date <= last:
            continue  # a first message of the day the rule was last said may be where it was said
        if not mentions_axis(r, axis) or restates_limit(r.text, rule_text):
            continue
        if r.lead and not mentions_axis(Release(r.conv_id, r.date, r.scope, r.lead, prev=r.prev), axis):
            continue  # a window extends a sentence that names the rule; the others are read on their own
        if (
            is_reaffirmation(r.text, axis.phrases)
            or complains(r.text, axis)
            or quotes_draft(r.text, r.prev, axis)
            or (axis.phrases and reaffirms_term(r.text, axis.phrases))
            or same_axis_rule(r.text, axis, r.prev)
            or other_axis_rule(r.text, axis, r.prev)
        ):
            continue
        if (
            axis.phrases
            and not axis.group
            and clear_lift(r.text)
            and r.date
            and last
            and r.date > last
            and (len(lifters) >= 2 or _STANDING_LIFT.search(r.text))
        ):
            continue  # a ban taken back in a clear form, said twice or as a standing change: `recency` retires it
        out.append(r)
    return out
