"""Release-type language: wording that loosens, lifts or takes back a rule ("you can use 'raw' again", "no word limit
any more", "hashtags are your call now").

tonebank does not decide what such a sentence does to an earlier rule. It only recognises the wording so that the
sentence is filed in the history of the topic it talks about, next to the rules it may change (see `topics`).
"""

from __future__ import annotations

import re

from .rulekinds import QUOTE_RE, Structured, lift_rule, strip_fillers, suspends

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
    r"(?:when|if)\s+(?:it|they|that)\s+fits?|free\s+to|feel\s+free|go(?:ing)?\s+ahead|happy\s+(?:for|with|to|about)|up\s+to\s+you|your\s+call|whatever|"
    r"exceptions?)\b",
    re.I,
)
# Strong release cues, whatever else the sentence says.
_ALWAYS = re.compile(
    r"\b(?:(?:can|could|may)\b[^.!?]{0,40}\b(?:now|these\s+days)\b|(?:any|whatever)\s+(?:length|number|size)\b|no\s+longer|any\s?more|lift(?:ed|ing|s)?|bother(?:s|ed|ing)?|"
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
    r"easy\s+(?:about|with)|stopped\s+(?:fussing|worrying|minding|caring|fretting)|(?:come|coming|came)\s+round|"
    r"on\s+reflection|back\s+in|keep\s+\S+\s+in|can\s+(?:stay|go)|"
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
# the part of a refusal that says something is not acceptable ("isn't allowed", "no longer okay")
_NOT_OK = re.compile(
    r"\b(?:not|isn'?t|aren'?t|wasn'?t|never|hardly|far\s+from|no\s+longer)\s+(?:\w+\s+)?"
    r"(?:fine|ok|okay|alright|all\s+right|allowed|permitted|acceptable|welcome|good|cool|appropriate|right)\b",
    re.I,
)
_STOP_WORRYING = re.compile(r"\bstop\s+(?:avoiding|banning|worrying|minding|caring|fretting)\b", re.I)


def release_language(sentence: str, soft: bool = True) -> bool:
    """True when a sentence carries release-type language: it may take a rule back, or loosen it. Deliberately wide:
    a false positive only files one more sentence in a history, a false negative would hide a take-back from it. With
    `soft` False the cues that also open an ordinary replacement ("you can say ...") are not counted."""
    s = strip_fillers(" ".join(sentence.split()))  # "okay so ...", "right, ..." open a sentence; they approve nothing
    if len(s.split()) < 2:
        return False  # "Fine." on its own is an acknowledgement of a draft, not a release
    s = _IN_MIND.sub(" ", s)
    prohibition = _DIRECTIVE.search(s) is not None
    s = _DIRECTIVE.sub(" ", s)  # "never use 'X' any more" is a prohibition, not a release; neither is its object
    if prohibition:  # "never say delighted, it means nothing any more": the rest of the sentence is its reason
        s = _REASON_TAIL.sub(" ", s)
    plain = QUOTE_RE.sub(lambda m: " " + m.group(0).strip("'\"\u2018\u2019\u201c\u201d") + " ", s)
    if _STOP_WORRYING.search(plain):
        return True
    cleaned = _REFUSAL.sub(" ", plain)
    if cleaned != plain:  # "isn't allowed any more", "no longer okay": a refusal, so its "any more" is part of it
        cleaned = _REASON_TAIL.sub(" ", cleaned)
    if _ALWAYS.search(cleaned) or _MIND.search(cleaned) or (soft and _SOFT.search(cleaned)):
        return True
    if _APPROVAL.search(cleaned):
        return True
    return bool(_GATED.search(cleaned) and _NEGATED.search(cleaned))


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
        or bool(lift_rule(" ".join(sentence.split())))
    )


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


# "'Spellbinding' stays banned.", "Still no 'elevated'.", "Spelling stays British, as ever.": a rule said again.
_AFFIRM = re.compile(r"\b(?:still|stays?|remains?|as\s+(?:ever|always|before|usual)|once\s+more)\b", re.I)


def affirms(sentence: str) -> bool:
    """A sentence that says a rule goes on holding. It is only filed when it names a topic (see `topics`)."""
    return bool(_AFFIRM.search(sentence))


_PROHIBITION = re.compile(
    r"^(?:(?:actually|sorry|please|and|but|so|well|ok|okay|no wait)[,:]?\s+)*(?:never|don'?t|do not|stop|no more)\b|"
    r"^no\s+[\w' -]+?,?\s+(?:ever\s+again|any\s?more|at\s+all)\b",
    re.I,
)


_GIVES_BACK = re.compile(r"\b(?:again|now|any ?more|no longer|fits?|your call|up to you)\b", re.I)


def mention_kind(sentence: str) -> str:
    """How a sentence that has no rule shape reads: `ban` (starts with a prohibition, or refuses something: "isn't
    allowed any more"), `release` (gives something back: "use it if it fits", "your call now") or `mention` (anything
    else: it says that something still holds, or states a rule in words tonebank could not read). The label only
    describes the wording; the quote is what counts."""
    text = sentence.strip()
    if _PROHIBITION.search(text) or _NOT_OK.search(text):
        return "ban"
    if re.search(r"\bcan\s+(?:stay|go)\b", text, re.I):
        return "release"
    if affirms(sentence) and not _GIVES_BACK.search(sentence):
        return "mention"
    if release_language(sentence):
        return "release"
    return "mention"


_ACK = re.compile(
    r"^(?:fine|ok|okay|sure|yes|yep|yeah|great|perfect|good|thanks|thank you|lovely|cool|alright|done)\b[,.!]*\s*", re.I
)


def drop_acknowledgement(sentence: str) -> str:
    """ "Fine, keep sparkly in." is a statement about sparkly with an acknowledgement in front; "Fine." is only the
    acknowledgement (returned as an empty string)."""
    rest = _ACK.sub("", sentence.strip(), count=1)
    return (
        rest if rest != sentence.strip() and len(rest.split()) >= 2 else ("" if rest != sentence.strip() else sentence)
    )


_KINDS = (
    r"social(?:\s+posts?)?|posts?|snapboard|captions?|emails?|e-mails?|letters?|newsletters?|dispatch|website|web\s?site|"
    r"changelog|replies|invoices?|blog|press\s+releases?|commits?|docs?|headings?|titles?|proposals?|messages?|"
    r"clients?|customers?|competition|product\s+name"
)
_LIMITED = re.compile(
    rf"\b(?:{_KINDS})\b|\b(?:only\s+(?:in|on|for|when)|except|unless|when\s+it'?s|as\s+the)\b",
    re.I,
)


def limited_to_a_kind(quote: str) -> bool:
    """True when the user's own words limit the rule to a kind of writing or an occasion ("on social posts, at most
    2 emojis", "fine when it's the product name"). `writing` alone never says so: it is a guess from the chat."""
    return bool(_LIMITED.search(quote or ""))
