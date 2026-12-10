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
from .termclash import phrase_in, term_use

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


@dataclass
class Release:
    """One sentence a user wrote that carries release-type language."""

    conv_id: str
    date: str  # YYYY-MM-DD or ""
    scope: str
    text: str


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


def one_off(sentence: str) -> bool:
    """A sentence that applies to one draft only ("this time it's fine to ...") takes nothing back. "No need to avoid X
    any more" is a suspension in form but a release in fact, so a sentence with a standing word is not a one-off."""
    return suspends(sentence) and not _STANDING_WORD.search(sentence)


def clear_lift(sentence: str) -> bool:
    """A sentence `lift_rule` reads: the rule is retired by it, in a form recency resolves."""
    return bool(lift_rule(" ".join(sentence.split())))


def contested_by(rule_text: str, first: str, last: str, releases: list[Release]) -> list[Release]:
    """The release sentences that may have taken the rule back: they name its term, carry release-type language and are
    dated no earlier than the last chat that states the rule (undated ones count). A sentence a later chat uses to
    retire the rule in a clear form is left to `recency`; it is not listed here."""
    banned, unit = ruled_terms(rule_text)
    if not banned and not unit:
        return []
    out: list[Release] = []
    for r in releases:
        if r.date and last and r.date < last:
            continue
        if not mentions_term(r.text, banned, unit) or restates_limit(r.text, rule_text):
            continue
        if clear_lift(r.text) and r.date and last and r.date > last:
            continue
        out.append(r)
    return out
