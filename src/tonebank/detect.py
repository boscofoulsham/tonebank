"""Deterministic, explainable correction detection and rule extraction.

A human turn that directly follows an assistant turn is scored sentence by sentence against a
fixed list of lexical cues (see CUES). Each cue has a score weight and an "action" weight: the
score decides whether the turn is a correction at all, the action weight decides whether a
sentence states something reusable enough to become a rule. Nothing here calls a model.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

from .models import Conversation, Pair, Turn
from .releases import TERM_KINDS, release_language, without_terms
from .rulekinds import (
    _STOP_FIRST,
    NUM,
    canon_unit,
    countable_in,
    has_signoff,
    kind_of,
    refers_to_earlier_words,
    strip_fillers,
    strip_signoff,
    structured_rules,
    suspends,
)

MAX_TURN_CHARS = 1500  # longer human turns are treated as pasted material / new tasks

ADJ = (
    r"(?:formal|stiff|stuffy|corporate|salesy|sales-y|pushy|wordy|verbose|long|lengthy|short|casual|"
    r"chatty|robotic|generic|cold|warm|polite|flowery|fluffy|blunt|abrupt|bland|boring|stilted|"
    r"gushing|apologetic|desperate|needy|aggressive|impersonal|vague|complicated|technical|jargony|"
    r"dry|emotional|enthusiastic|excited|over-the-top|overfamiliar|promotional|hypey)"
)
_Q = (
    r"(?:\"[^\"]{2,80}\"|“[^”]{2,80}”|‘[^’]{2,80}’|"
    r"(?<![\w'])'(?=\S)[^']{2,80}?(?<=\S)'(?!\w))"
)
_FILLER = r"(?:(?:please|and|but|also|ok|okay|so|just|now|again|actually|then)[,\s]+)*"
_STYLE_VERB = (
    r"(?:say|says|saying|write|writing|use|using|open|opening|start|starting|begin|beginning|sign|"
    r"signing|call|calling|refer|address|put|type|end|ending|close|closing|finish|ban|avoid|drop|"
    r"dropping|remove|removing|replace|swap|change|prefer|include|add|mention|with)"
)
_NOX_NOUN = (
    r"(?:emojis?|emoticons?|exclamation(?:\s+marks?|\s+points?)?|exclamations|em[\s-]?dash(?:es)?|"
    r"dashes|jargon|buzzwords?|hashtags?|bullet(?:\s+points?|s)?|headings?|headers?|bold|italics|"
    r"caps|all caps|ellipsis|ellipses|filler|fluff|preamble|intro(?:duction)?|apolog(?:y|ies)|"
    r"pleasantries|small talk|sign-?off|greeting|salutation|disclaimers?|caveats?|hedging|adverbs|"
    r"clich[eé]s?|idioms?|puns?|slang|contractions|abbreviations|acronyms|semicolons|colons|"
    r"parentheses|brackets|quotes|quotation marks)"
)
_TONE_SHAPES = (
    r"(?:casual|short|shorter|brief|friendly|warm|direct|formal|simple|punchy|plain|concise|"
    r"informal|professional|polite|human|natural|upbeat|relaxed|conversational)"
)


@dataclass(frozen=True)
class Cue:
    name: str
    pattern: re.Pattern[str]
    weight: int  # contribution to the turn score
    action: int  # contribution to "this sentence is a reusable rule"


def _c(name: str, pat: str, weight: int, action: int | None = None) -> Cue:
    return Cue(name, re.compile(pat, re.I), weight, weight if action is None else action)


CUES: list[Cue] = [
    _c("no_at_start", r"^(?:no|nope|nah)(?=[,.!:;—-])|^(?:no|nope|nah)\s+(?:that|this|it)\b", 2, 0),
    _c(
        "dont",
        _FILLER + r"(?:don'?t|do not|dont|stop|avoid|quit|no need to)\b"
        r"(?!\s+(?:worry|hesitate|forget|bother|panic|stress|mind|rush|hurry|know|think|understand|"
        r"see|have|get it|need|by\b|there\b|here\b))",
        3,
    ),
    _c(
        "never_verb",
        r"\bnever\s+(?:say|use|write|start|begin|open|sign|include|mention|put|call|add|send|end|"
        r"close|finish|refer|address|type|apolog|be\b|sound|ask|use|give|make|talk|speak|reply|respond|"
        r"offer|thank|exceed|go over|repeat|use|lead|bury|assume|promise|guess|overpromise)",
        3,
    ),
    _c(
        "always_verb",
        r"\balways\s+(?:sign|start|begin|open|end|close|finish|use|write|say|include|put|add|address|"
        r"call|keep|mention|refer|lead|reply|answer|offer|thank|give|spell)",
        3,
    ),
    _c("too_adj", rf"\b(?:too|overly|way too|much too|so)\s+{ADJ}\b", 3),
    _c("too_much", r"\btoo\s+(?:much|many)\s+\w+", 3),
    _c(
        "make_tone",
        r"\bmake it (?:a bit |a little |much |way |more )?(?:chill|human|casual|relaxed|friendly|personal|natural|"
        r"warm|polite|formal|professional|punchy|snappy|short|brief|plain|simple)\b",
        3,
    ),
    _c("slightly", rf"\b(?:a\s+(?:bit|little)|slightly|kind of|kinda|a tad)\s+(?:too\s+)?{ADJ}\b", 3),
    _c("not_enough", rf"\b(?:not|isn'?t|aren'?t|wasn'?t)\s+(?:{ADJ}|\w+)\s+enough\b", 3),
    _c(
        "comparative",
        r"\b(?:shorter|(?<!no )longer(?!\s+(?:term|than|time|period|run|while))|briefer|simpler|punchier|warmer|friendlier|snappier|tighter|plainer|"
        r"softer|sharper|more\s+(?:concise|casual|direct|formal|polite|human|natural|specific|"
        r"personal|conversational|professional|friendly|relaxed|upbeat|positive|confident|assertive|"
        r"neutral|plain|succinct|brief|clear|detailed|playful|warm)|less\s+(?:formal|salesy|wordy|"
        r"corporate|stiff|robotic|fluffy|flowery|verbose|pushy|apologetic|polite|gushing|"
        r"enthusiastic|excited|stuffy|jargon|jargony|technical|generic|cold|dry|aggressive|"
        r"desperate|needy))\b",
        3,
    ),
    _c("instead", r"\binstead\b", 2),
    _c(
        "i_said",
        r"\b(?:i\s+(?:just\s+|already\s+|specifically\s+)?(?:said|asked|told you|meant)\s+"
        r"(?:for\s+|you\s+to\s+|that\s+)?(?:it|no|not|don'?t|keep|make|use|short|casual|brief|shorter|less|"
        r"more|to|be|a\s+(?:short|brief|casual))\b|"
        r"as i (?:said|asked|mentioned)|like i (?:said|asked)|i didn'?t (?:ask|say|want|mean))\b",
        3,
        0,
    ),
    _c(
        "not_what_i_meant",
        r"\b(?:not|isn'?t|wasn'?t)\s+(?:what|how)\s+(?:i|that|this)\b|\bnot\s+like\s+that\b|"
        r"\b(?:that|this|it)(?:'s|\s+is|\s+was)?\s+(?:not\s+(?:right|it|quite right)|wrong|"
        r"not good|no good|still wrong)\b",
        3,
        0,
    ),
    _c(
        "sounds_like",
        r"\b(?:sounds?|reads?|feels?|comes? across|looks?)\s+(?:(?:too|so|really|very|a bit|a little|"
        r"just|exactly|super|pretty|quite|way|rather|far)\s+)*(?:like\s+)?(?:an?\s+)?(?:ai|robotic|robot|chattergen|gpt|bot|ad|marketing|"
        r"advert|corporate|template|templated|press release|brochure|sales pitch|spam|generic|"
        r"canned|stiff|fake|insincere|salesy|pushy|cold|desperate|needy|formal|stuffy)\b",
        3,
    ),
    _c(
        "ai_ish",
        r"\b(?:ai|chattergen|robot)(?:-|\s)?(?:ish|sounding|like|y|generated)\b|\bwritten by (?:ai|a robot)\b",
        3,
    ),
    _c(
        "length_limit",
        r"\b(?:under|below|max(?:imum)?(?:\s+of)?|at most|no more than|within|less than|fewer than|"
        r"up to|limit(?:ed)? to|capped at)\s+" + NUM + r"\s+(?:words?|sentences?|lines?|paragraphs?|"
        r"characters?|chars|bullets?)\b",
        3,
    ),
    _c(
        "keep_it",
        r"\bkeep\s+(?:it|this|them|these|emails?|replies|messages?|posts?|captions?|things|responses?)"
        r"\s+(?:\w+\s+)?(?:short|brief|casual|simple|friendly|warm|direct|formal|polite|punchy|plain|"
        r"tight|concise|light|professional|human|snappy)\b",
        3,
    ),
    _c(
        "want_it",
        r"\b(?:i\s+)?(?:want|need|prefer|would like|'d like|like)\s+(?:it|this|them|these|"
        r"the\s+\w+(?:\s+\w+)?)\s+(?:to\s+(?:be|sound|read|feel|come across)\s+)?(?:a\s+bit\s+|"
        rf"a\s+little\s+|much\s+|way\s+)?(?:more\s+|less\s+)?{_TONE_SHAPES}\b",
        3,
    ),
    _c(
        "no_x",
        r"(?:^|[,;:]\s*|\b(?:and|also|plus|please|but)\s+)(?:no|without|skip|lose|cut|ditch|drop|"
        rf"remove|delete)\s+(?:the\s+|any\s+|all\s+|those\s+|these\s+|that\s+)?{_NOX_NOUN}\b",
        3,
    ),
    _c(
        "quoted_style_verb",
        rf"\b{_STYLE_VERB}\b[^\"'“‘]{{0,30}}{_Q}",
        2,
        3,
    ),
    _c(
        "change_to_quoted",
        rf"\b(?:change|replace|swap|switch)\b[^.]{{0,60}}?{_Q}[^.]{{0,30}}?\b(?:to|with|for)\b[^.]{{0,30}}?{_Q}",
        3,
    ),
    _c("say_not_quoted", rf"\b(?:say|write|use)\s+{_Q}\s*(?:,\s*)?(?:not|instead of|rather than)\s+{_Q}", 3),
    _c(
        "sign_off_with",
        r"\b(?:sign|end|close|finish|start|open|begin)\s+(?:it\s+|this\s+|them\s+|emails?\s+|"
        r"the\s+\w+\s+|your\s+\w+\s+|replies\s+)?(?:off\s+)?(?:with|using)\b",
        3,
    ),
    _c(
        "address_as",
        r"\b(?:address|call|refer to|greet)\s+(?:them|him|her|customers?|clients?|people|me|us|"
        r"the\s+\w+)\s+(?:as|by|with|using)\b",
        3,
    ),
    _c(
        "edit_verb",
        _FILLER + r"(?:(?:can|could) you (?:please )?)?(?:remove|delete|drop|cut|skip|ditch|lose|trim|"
        r"tighten|shorten|simplify|rewrite|redo|rephrase|reword|redraft|rework|revise|replace|swap|"
        r"change|soften|tone down|tone it down|dial (?:it )?(?:down|back)|cut back|strip|scrap|ban)\b",
        2,
        0,
    ),
    _c(
        "polite_request",
        r"\b(?:can|could|would)\s+you\s+(?:please\s+)?(?:rewrite|redo|rephrase|reword|redraft|"
        r"shorten|trim|tighten|simplify|soften|tone|revise)\b",
        2,
        0,
    ),
    _c(
        "make_it",
        r"\bmake\s+(?:it|this|that|them|these|the\s+\w+(?:\s+\w+)?)\s+(?:a\s+bit\s+|a\s+little\s+|"
        r"much\s+|way\s+|slightly\s+|far\s+)?(?:more|less|shorter|longer|simpler|warmer|friendlier|"
        r"punchier|tighter|casual|formal|brief|direct|polite|plain|clear|short|long|human|natural|"
        r"snappy|personal|professional|concise|friendly)\b",
        2,
        0,
    ),
    _c(
        "dislike",
        r"\bi\s+(?:really\s+)?(?:don'?t|do not|didn'?t|dislike|hate)\s+(?:like|love|want|need|ask for|think)\b",
        2,
        0,
    ),
    _c(
        "style_word",
        r"\b(?:tone|voice|style|wording|phrasing|register|sign-?off|greeting|salutation|jargon|buzzwords?)\b",
        1,
        0,
    ),
]

_PRAISE = re.compile(
    r"^(?:thanks|thank you|thx|perfect|great|nice|love it|looks good|that works|brilliant|awesome|"
    r"cheers|lovely|excellent|good|fab|amazing|wonderful|yes|yep|exactly|"
    r"that'?s (?:great|perfect|fine|good|better|much better|exactly))\b",
    re.I,
)
_QUESTION_START = re.compile(
    r"^(?:what|why|how|when|where|who|which|is|are|do|does|did|should|would|will|was|were|has|have|am|"
    r"(?:don'?t|doesn'?t|didn'?t|isn'?t|aren'?t|wasn'?t|won'?t|can'?t|wouldn'?t|shouldn'?t|couldn'?t)"
    r"\s+(?:you|it|they|we|this|that|he|she|there))\b",
    re.I,
)
_NO_LEAD = re.compile(r"^(?:no|nope|nah)[,.!\s]+", re.I)
_CODE_FENCE = re.compile(r"```.*?```", re.S)
_SPLIT = re.compile(
    r"(?<=[.!?])(?<!e\.g\.)(?<!i\.e\.)(?<!etc\.)(?<!vs\.)(?<!Mr\.)(?<!Ms\.)(?<!Dr\.)(?<!Mrs\.)"
    r"\s+(?=[A-Za-z0-9\"'\u201c\u2018(\[])|\n+"
)
_AND_SPLIT = re.compile(
    r",?\s+and\s+(?=(?:no|don'?t|do not|never|without|stop|avoid|lose|drop|cut|ditch|skip)\b)|"
    r"\s+also\s+(?=(?:no|don'?t|never|use|keep|avoid|sign|write|make|its|it's|we|i)\b)|"
    r",?\s+and\s+(?=(?:use|spell|write|say|stick to|go with|its|it's)\s)|"
    r",\s+(?=(?:in\s+(?:the\s+)?)?imperative\b)|"
    r",\s+(?=(?:\d+|one|two|three|four|five|six|ten)\s+(?:at most|max|maximum|tops)\b)|"
    r"\s+and\s+(?=(?:more|less|shorter|longer|simpler|warmer|friendlier|punchier|tighter|snappier|too)\b)|"
    r",\s+(?=(?:more|less|shorter|longer|simpler|keep|make|no|don'?t|stop|avoid|sign|"
    r"sound|be|max|at most|lose|drop|ditch|skip|imperative|active voice|plain english)\b)|"
    r"(?<!['\"\u2019\u201d]),\s+(?=never\b)(?!never\s+again\b)|,\s+(?=never\b)(?!never\s+['\"\u2018\u201c]|never\s+again\b)|"
    r",\s+(?=(?:\d+|one|two|three|four|five|six)\s+(?:hashtags?|emojis?|words?|sentences?)\b)|"
    r",?\s+and\s+(?=(?:call|sign|open|start|begin|close|end|keep|put|make)\b)|"
    r",?\s+and\s+(?=you\s+(?:can|may|could|should|must)\b)|"
    r",?\s+and\s+(?=['\"\u2018\u201c][^'\"\u2019\u201d]{2,40}['\"\u2019\u201d]\s*(?:->|\u2192|=>))|"
    r",\s+(?=(?:we|i)\s+(?:always|only)\s+(?:use|write|sign|open|start|end)\b)|"
    r",?\s+and\s+(?=(?:only\s+)?(?:\d+|one|two|three|four|five|six|ten)\s+[a-z]+(?:\s+(?:marks?|points?))?\s+(?:max|maximum|tops|at most)\b)|"
    r",\s+(?!(?:those|these|they|that|it|this)\s)(?=(?:['\"\u2018\u201c][^'\"\u2019\u201d]{2,40}['\"\u2019\u201d]|[\w-]+(?:\s+[\w-]+){0,3})\s+(?:is|are)\s+(?:now\s+)?"
    r"(?:banned|forbidden|off[- ]limits|a no[- ]no|verboten)\b)",
    re.I,
)
_LIST_HEAD = re.compile(r"^[^:\"\u201c]{3,60}:\s*(?=(?:no|never|don'?t|avoid|stop|drop)\b)", re.I)
_BULLET = re.compile(r"^\s*(?:[-*•]+|\d+[.)])\s+")
_APOS = re.compile(r"(?<=\w)’(?=\w)")


_SPOKEN = re.compile(r"(?<![\w-])(?:full stop|comma|period|new paragraph|new line)(?![\w-])", re.I)
_SPOKEN_BLOCK = re.compile(
    r"\b(?:a|an|the|no|any|use|using|oxford|serial|more|fewer|that|this|with|without|of|your|add|adding|avoid|stop|drop|"
    r"remove|delete|cut|fix|those|these|too|many|much|every|each|some|between|after|before|trial|grace|notice|free|"
    r"time|same|long|short|per|during|over|within|for|in|on|at|full)\s+$",
    re.I,
)
_SPOKEN_WEAK_BLOCK = re.compile(
    r"\b(?:free|time|long|short|per|for|in|on|at|over|within|during|after|before|between)\s+$", re.I
)
_SPOKEN_RULE_START = re.compile(
    r"^(?:sign|open|start|begin|end|never|always|no|don'?t|dont|keep|use|make|more|less|under|max|ban|and|also|"
    r"remove|drop|skip|stop|too|good|dear|hi|hello|hey|write|say|call|please|ok|okay|only|at most)\b",
    re.I,
)
# "dont say woofderful full stop never say dreamy": a lone "full stop" before a new rule ends the clause
_SPOKEN_STOP_RULE = re.compile(r"^(?:never|always|dont|don't|do not|under|keep|no|avoid|stop|sign|open|use)\b", re.I)
_SPOKEN_AFTER_BLOCK = re.compile(r"^\s+(?:splices?|splicing|rules?|usage|of|and|or|instead|before)\b", re.I)


_SPOKEN_QUOTE = re.compile(
    r"(?<![\w-])(?:open\s+quotes?|begin\s+quotes?|quote)\s+(?P<q>[^\n]{1,120}?)\s+"
    r"(?:end\s+quotes?|close\s+quotes?|unquote|end\s+of\s+quotes?)(?![\w-])",
    re.I,
)
# "no comma this is too casual": a dictated "no," at the start of a turn, not a rule about commas
_SPOKEN_LEAD_NO = re.compile(r"^\s*(?:no|nope|nah|yes|ok|okay|right|sorry|hmm+|ugh)\s+(?=comma\b)", re.I)


def dequote_spoken(text: str) -> str:
    """Dictation says "quote regards comma the crew end quote": put the quote marks back."""
    return _SPOKEN_QUOTE.sub(lambda m: '"' + m.group("q").strip() + '"', text)


# "no comma this is too casual": a lone dictated "No," before a clause, not a rule about commas
_SPOKEN_NO_CLAUSE = re.compile(r"^\s*no comma\s+(?:this|that|it|it'?s|its|the|these|those|i|we|you|too)\b", re.I)


def despeak(text: str) -> str:
    """Voice dictation says "quote ... end quote", "comma", "full stop" and "period": turn them back into marks.

    Two or more spoken marks in a turn are dictation. A lone "comma" counts when it sits between two clauses
    ("a bit stiff comma make it warmer") and a lone "full stop" or "period" when it ends the turn."""
    text = dequote_spoken(text)
    hits = list(_SPOKEN.finditer(text))
    if not hits:
        return text
    lead_no = _SPOKEN_LEAD_NO.match(text) if len(hits) >= 2 or _SPOKEN_NO_CLAUSE.match(text) else None

    def blocked(m: re.Match[str]) -> bool:
        before = text[max(0, m.start() - 16) : m.start()]
        if not _SPOKEN_BLOCK.search(before):
            return False
        if m.group(0).lower() in ("period", "full stop") and _SPOKEN_WEAK_BLOCK.search(before):
            after = text[m.end() :].strip()
            if len(hits) >= 3 and not _SPOKEN_AFTER_BLOCK.match(" " + after):
                return (
                    False  # plainly dictated: "dont say just checking in period this needs to be more formal comma ..."
                )
            # "never say hassle free period": a period that ends the turn or the clause before a new rule
            return bool(after) and not _SPOKEN_RULE_START.match(after)
        return True

    real = [m for m in hits if not blocked(m) or (lead_no is not None and m.start() == lead_no.end())]
    if len(real) < 2:
        keep = []
        for m in real:
            word = m.group(0).lower()
            after = text[m.end() :]
            if (
                word == "comma"
                and re.match(r"^\s+[a-z]", after)
                and not _SPOKEN_AFTER_BLOCK.match(after)
                or word in ("full stop", "period")
                and (not after.strip(" \t\n.!?") or _SPOKEN_STOP_RULE.match(after.strip()))
            ):
                keep.append(m)
        real = keep
    if not real:
        return text
    out, last = [], 0
    for m in real:
        word = m.group(0).lower()
        out.append(text[last : m.start()].rstrip())
        out.append("," if word == "comma" else "." if word in ("full stop", "period") else "\n")
        last = m.end()
    out.append(text[last:])
    joined = re.sub(r"\s+([,.])", r"\1", " ".join(x for x in out if x != "")).replace(" \n ", "\n")
    return re.sub(r"[ ]{2,}", " ", joined)


_SPACED_BANG = re.compile(
    r"\b(one|1|a single|single|two|2|no|zero|0)\s+!(?=\s|$|[.,;])|\s!\s+(?=(?:max|maximum|tops|at most)\b)", re.I
)


def _bang_words(m: re.Match[str]) -> str:
    return f"{m.group(1)} exclamation mark" if m.group(1) else " exclamation marks "


_SELF_CORRECT = re.compile(
    r"(?:(?<=[.!?,;:])|(?<=^)|(?<=\s))\s*\b(?:no,?\s+wait|wait,?\s+no|actually,?\s+no|no,?\s+actually|no,?\s+sorry|sorry,?\s+no|actually|i mean|sorry,?\s+i\s+mean(?:t)?|scratch that|make that)\b"
    r"\s*(?::|\bcolon\b|[,;.-])?\s+(?=\S)",
    re.I,
)
_VALUE_LEAD = re.compile(
    r"(?:sign(?:ing)?[\s-]*(?:it\s+|them\s+)?off(?:\s+(?:with|as))?|"
    r"(?:open|start|begin|end|close|finish)\w*(?:\s+\w+){0,2}?\s+with|greet\w*(?:\s+\w+){0,3}?\s+with)\s*[:=-]?\s*",
    re.I,
)


_NUMBER_WORDS = {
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
        ]
    )
}
_NUMBER_WORDS.update(
    {
        w: 10 * n
        for n, w in enumerate(["x", "x", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"])
    }
)
_NUMERAL = re.compile(
    r"\b("
    + "|".join(sorted((w for w in _NUMBER_WORDS if w != "x"), key=len, reverse=True))
    + r")(?:[\s-]+(one|two|three|four|five|six|seven|eight|nine)\b)?",
    re.I,
)


def _numerals(text: str) -> str:
    """ "under seventy words": the spelled-out numbers as digits, so that "no wait sixty words" can replace them."""

    def digits(m: re.Match[str]) -> str:
        n = _NUMBER_WORDS[m.group(1).lower()]
        if m.group(2):
            if n < 20:  # "ten one" is two numbers, not 11
                return m.group(0)
            n += _NUMBER_WORDS[m.group(2).lower()]
        return str(n)

    return _NUMERAL.sub(digits, text)


def self_correct(text: str) -> str:
    """ "sign off cheers, tove. no wait: stay sweet, tove": the words after the marker replace the value before it.

    A sign-off or greeting keeps its lead ("sign off") and takes the new value; a number is replaced by the new
    number; a correction that is a rule on its own ("no wait, keep it under 60 words") replaces the clause before
    it. Only a marker that follows a clause with such a value counts: "actually" in running prose does not."""
    for _ in range(3):
        m = _SELF_CORRECT.search(text)
        if m is None:
            return text
        before, after = text[: m.start()].rstrip(), text[m.end() :]
        cut = re.search(r"[.!?]\s", after + " ")
        new, tail = (after[: cut.start()], after[cut.start() + 1 :]) if cut else (after, "")
        new = new.strip().rstrip(".!?")
        start = max(before.rfind(". "), before.rfind("! "), before.rfind("? "), before.rfind("\n")) + 1
        clause = before[start:]
        leads = list(_VALUE_LEAD.finditer(clause))
        if leads and new and len(new.split()) <= 6 and not _VALUE_LEAD.search(new) and not _STOP_FIRST.match(new):
            keep = before[: start + leads[-1].end()]
            text = f"{keep}{new}. {tail}".strip()
        elif re.search(r"\d", _numerals(clause)) and re.match(r"^(?:\w+\s+){0,2}?\d+", _numerals(new)):
            nm = re.match(r"^(?:\w+\s+){0,2}?(\d+)(.*)$", _numerals(new))
            num, unit = nm.group(1), nm.group(2).strip(" .,;")  # type: ignore[union-attr]
            swapped = re.sub(r"\d+", num, _numerals(clause), count=1).rstrip(".,; ")
            if unit and re.search(r"\d$", swapped):
                swapped += " " + unit  # "under sixty no wait fifty words": the unit follows the correction
            text = f"{before[:start]}{swapped}. {tail}".strip()
        elif new and structured_rules(new):
            text = f"{before[:start]}{new}. {tail}".strip()
        else:
            return text
    return text


_TYPO_VOCAB = (
    "exclamation", "exclamations", "hashtags", "emojis", "contractions", "informal", "british", "american", "spelling",
    "abbreviations", "apostrophes", "formal", "conventional",
)  # fmt: skip


def fix_typos(text: str) -> str:
    """A near miss of a word the rule shapes depend on ("exclamtion", "brittish") is read as the word."""

    def fix(m: re.Match[str]) -> str:
        w = m.group(0)
        if len(w) < 7 or w.lower() in _TYPO_VOCAB:
            return w
        near = difflib.get_close_matches(w.lower(), _TYPO_VOCAB, n=1, cutoff=0.86)
        return near[0] if near and near[0][0] == w[0].lower() else w

    return re.sub(r"[A-Za-z]{7,}", fix, text)


def clean_turn(text: str) -> str:
    text = fix_typos(text)
    text = _SPACED_BANG.sub(_bang_words, self_correct(despeak(_APOS.sub("'", text))))
    text = _CODE_FENCE.sub(" ", text)
    return "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith(">"))


_QUOTE_COMMA_NO = re.compile(r"(['\"\u2019\u201d]),\s+(no|nope|never)(?=\s*[.!]*\s*$)", re.I)


def split_sentences(text: str) -> list[str]:
    out = []
    for piece in _SPLIT.split(text):
        piece = _QUOTE_COMMA_NO.sub(r"\1 \2", piece)  # "'game-changing', no." is one clause
        for s in _AND_SPLIT.split(piece):
            s = _LIST_HEAD.sub("", _BULLET.sub("", s)).strip().rstrip(",;").strip()
            if s:
                out.append(s)
    return out


def is_pure_question(s: str) -> bool:
    return s.rstrip().endswith("?") and bool(_QUESTION_START.match(s.strip()))


_STRUCTURED = Cue("structured", re.compile(r"(?!)"), 3, 3)


def match_cues(sentence: str, prev: str = "", context: bool = False, turn: str = "") -> list[Cue]:
    cues = [c for c in CUES if c.pattern.search(sentence)]
    if structured_rules(sentence, False, prev, context, turn) and not any(c.weight >= 3 for c in cues):
        cues.append(_STRUCTURED)  # a plain style rule with no corrective wording: "Use British spelling."
    return cues


@dataclass
class SentenceScore:
    text: str
    score: int
    action: int
    cues: list[str]


def score_turn(text: str, prev: str = "") -> tuple[int, list[SentenceScore], bool]:
    """Score a human turn. Returns (total score, per-sentence scores, skipped_as_too_long).

    `prev` is the assistant draft the turn answers: it settles shapes that are only rules next to a draft that
    contains the thing ("guides not instructors", a bare "no adventure of a lifetime")."""
    if len(text) > MAX_TURN_CHARS:
        return 0, [], True
    sentences = split_sentences(clean_turn(text))
    context = any(structured_rules(x, False, prev, False, " ".join(sentences[:i])) for i, x in enumerate(sentences))
    praise = any(_PRAISE.match(_NO_LEAD.sub("", s)) for s in sentences)
    scored: list[SentenceScore] = []
    total = 0
    for n, s in enumerate(sentences):
        if is_pure_question(s):
            continue
        cues = match_cues(s, prev, context, " ".join(sentences[:n]))
        if praise:
            cues = [c for c in cues if c.name != "no_at_start"]
        sc = sum(c.weight for c in cues)
        ac = sum(c.action for c in cues)
        scored.append(SentenceScore(s, sc, ac, [c.name for c in cues]))
        total += sc
    return total, scored, False


# ---------------------------------------------------------------- rule normalisation

_LEADING = re.compile(
    r"^(?:(?:no|nope|nah)(?=[,.!:;\u2014-])|(?:ok|okay|yes|yeah|hmm+|ugh|argh|um|actually|sorry|thanks|thank you|great|"
    r"good|nice|perfect|hi|hey|well|so|and|but|also|please|just|again|still|right|alright)\b)[,.!:;\s\u2014-]*",
    re.I,
)
_TRAILING = re.compile(
    r"[,;\s]*(?:please|pls|plz|thanks|thank you|thx|hm+|lol|haha|btw|though|honestly|tbh|to be honest|like always|as always|as usual|"
    r"like usual|here or anywhere|everywhere|anywhere|remember|ok|okay)\s*[.!]*$",
    re.I,
)
_CMP_WORDS = (
    r"(?:(?:a bit|a little|much|way|slightly)\s+)?(?:shorter|longer|briefer|simpler|punchier|warmer|friendlier|"
    r"snappier|tighter|plainer|softer|more\s+\w+|less\s+\w+)"
)
_ADJ_THEN_CMP = re.compile(
    rf"^(?:(?:way|a bit|a little|much|so|really)\s+)*(?:too\s+)?\w[\w-]*(?:\s+for\s+[\w ]{{1,30}})?,\s*(?P<c>{_CMP_WORDS})$",
    re.I,
)
_SAID = re.compile(
    r"^(?:as |like )?i\s+(?:just |already |specifically )?(?:said|asked(?: you)?(?: to| for)?|told you(?: to)?|"
    r"meant)\s*[,:]?\s*",
    re.I,
)
_WANT_YOU_TO = re.compile(r"^(?:i\s+)?(?:want|need|would like|'d like)\s+you\s+to\s+", re.I)
_WANT_IT = re.compile(
    r"^(?:i\s+)?(?:want|need|prefer|would like|'d like|like)\s+(?:it|this|them|these|the\s+\w+(?:\s+\w+)?)\s+"
    r"(?:to\s+(?:be|sound|read|feel|come across)\s+)?",
    re.I,
)
_DONT_WANT = re.compile(r"^i\s+(?:don'?t|do not)\s+want\s+(?:it |this |them |you )?to\s+(\w+)\s*(.*)$", re.I)
_NEEDS_BE = re.compile(
    r"^(?:(?:it|this|that|the\s+\w+(?:\s+\w+)?)\s+)?(?:needs?\s+to|should|must|has\s+to|ought\s+to|has\s+got\s+to)\s+be\s+"
    r"(?P<c>(?:(?:a bit|a little|much|way|slightly)\s+)?(?:(?:more|less)\s+\w+|shorter|longer|briefer|simpler|punchier|warmer|"
    r"friendlier|snappier|tighter|plainer|softer))$",
    re.I,
)
_SUBJ = r"(?:(?:it|this|that|the\s+\w+(?:\s+\w+)?)(?:\s+(?:is|sounds|reads|feels|seems|looks)|'s)?\s+(?:all\s+)?)?"
_TOO_MUCH = re.compile(rf"^{_SUBJ}too\s+(?:much|many)\s+(.+)$", re.I)
_TOO = re.compile(
    rf"^{_SUBJ}(?:(?:way|much|far|a bit|a little|still|really|very|pretty|quite|so|just)\s+)*too\s+(.+)$",
    re.I,
)
_TOO_VERB = re.compile(r"^(?:it|this|that|the\s+\w+(?:\s+\w+)?)\s+(sounds|reads|feels|seems|looks)\b", re.I)
_SLIGHT = re.compile(rf"^{_SUBJ}(?:a\s+(?:bit|little)|slightly|kind of|kinda|a tad)\s+(?:too\s+)?(\w[\w-]*)$", re.I)
_NOT_ENOUGH = re.compile(rf"^{_SUBJ}(?:not|isn'?t)\s+(\w[\w-]*)\s+enough$", re.I)
_BARE_COMPARATIVE = re.compile(
    r"^(?:(?:a bit|a little|much|way|slightly)\s+)?(shorter|longer|briefer|simpler|punchier|warmer|"
    r"friendlier|snappier|tighter|plainer|softer|more\s+\w+|less\s+\w+)$",
    re.I,
)
_POLITE = re.compile(r"^(?:can|could|would)\s+you\s+(?:please\s+)?", re.I)
_SOUNDS = re.compile(r"^(?:(?:it|this|that)\s+)?(?:sounds|reads|feels)\s+(like\s+)?(.+)$", re.I)
_SOUND_COMMAND = re.compile(r"^(?:sound|read)\s+(?:more\s+|less\s+)?\w+", re.I)  # "Sound like a person." is an order
_CMP = (
    r"(?:(?:a bit|a little|much|way|slightly)\s+)?(?:shorter|longer|briefer|simpler|punchier|warmer|friendlier|"
    r"snappier|tighter|plainer|softer|more\s+\w+|less\s+\w+)"
)
_TWO_COMPARATIVES = re.compile(rf"^({_CMP})(?:,?\s+and\s+|,\s*)({_CMP})$", re.I)
_REASON_TAIL = re.compile(
    r"[,;]?\s*(?:because|since)\s+.*$|,\s*(?:this|that)\s+(?:is|isn'?t|'s)\b.*$|,\s*(?:she|he|they|it|we)(?:'s|'re|'ve|\s+is|\s+are)\b.*$|"
    r"[,;]?\s*(?:cut it |trim it )?(?:in half|by half)\b.*$|\s+at the same time$|"
    r"[,;]?\s+(?:(?:please|pls)\s+)?(?:its|it'?s|he'?s|she'?s|they'?re|that'?s|this is|that is)\s+(?:a|an|for|just|not|so|meant|the|my|our)\b.*$",
    re.I,
)
_TOO_MUCH_ALONE = re.compile(r"^(?:(?:way|far|much|still)\s+)*too\s+(?:much|many)$", re.I)
_GERUND = {"sounds": "sounding", "reads": "reading", "feels": "feeling", "seems": "seeming", "looks": "looking"}


_EMPTY_OBJECT = re.compile(
    r"^(?:never|do not|don'?t|stop|avoid)\s+\w+\s+(?:it|that|this|them|those|these|him|her)(?:\s+again)?$", re.I
)


_TONE_ADJ = (
    r"(?:formal|casual|informal|professional|polite|chatty|friendly|warm|stiff|stuffy|corporate|relaxed|conversational)"
)
_TONE_REASON = re.compile(
    rf"(?P<h>\b(?:(?:a bit|a little|much|way|slightly)\s+)?(?:more|less|too)\s+{_TONE_ADJ})\b[\s,;]*(?:(?:please|pls)\b[\s,;]*)?"
    r"(?:given|as|since|because|cos|seeing|considering|he'?s|she'?s|hes|shes|they'?re|theyre|it'?s|its|these\s+are|those\s+are)\b.*$",
    re.I,
)


_TONE_COMMA_REASON = re.compile(
    rf"(?P<h>\b(?:(?:a bit|a little|much|way|slightly)\s+)?(?:more|less)\s+{_TONE_ADJ})\b(?:\s+(?:please|pls))?\s*,\s+"
    r"(?!(?:and|but|or|also|keep|make|no|never|don'?t|use|sign|sound|be|max|at most|shorter|longer|simpler|"
    r"stop|avoid|write|say|start|open|end)\b)\w+(?:\s+\w+)+[.!]*$",
    re.I,
)


def strip_tone_reason(s: str) -> str:
    """ "More formal please, given these are corporate bookings." -> "More formal please": the reason is not the rule."""
    return _TONE_COMMA_REASON.sub(r"\g<h>", _TONE_REASON.sub(r"\g<h>", s))


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def normalise_rule(sentence: str) -> str | None:
    """Turn a corrective sentence into a short imperative rule, or None if nothing reusable is left."""
    s = " ".join(sentence.split())
    for _ in range(4):  # strip stacked fillers: "No, thanks, ..."
        t = _LEADING.sub("", s)
        if t == s:
            break
        s = t
    s = _TRAILING.sub("", s).strip().rstrip(".!? ")
    s = _SAID.sub("", s).strip()
    s = _REASON_TAIL.sub("", s).strip().rstrip(".!? ")
    s = _TRAILING.sub("", s).strip().rstrip(".!? ")
    if (m := _ADJ_THEN_CMP.match(s)) is not None and not _TWO_COMPARATIVES.match(s):
        s = "Make it " + m.group("c")
    if _TOO_MUCH_ALONE.match(s):
        return None
    if _EMPTY_OBJECT.match(s):
        return None  # "never write it": the rest of the sentence said what
    s = _POLITE.sub("", s).strip().rstrip("?").strip()
    s = _WANT_YOU_TO.sub("", s).strip()
    m = _DONT_WANT.match(s)
    if m:
        s = f"Do not {m.group(1)} {m.group(2)}".strip()
    elif (m := _TOO_MUCH.match(s)) is not None:
        s = f"Avoid too much {m.group(1)}" if m.group(0).lower().find("much") >= 0 else f"Avoid too many {m.group(1)}"
    elif (m := _TOO.match(s)) is not None:
        verb = _TOO_VERB.match(s)
        gerund = _GERUND[verb.group(1).lower()] if verb else "being"
        s = f"Avoid {gerund} too {m.group(1)}"
    elif (m := _SLIGHT.match(s)) is not None:
        s = f"Avoid being too {m.group(1)}"
    elif (m := _NOT_ENOUGH.match(s)) is not None:
        s = f"Be more {m.group(1)}"
    elif _SOUND_COMMAND.match(s):
        pass  # already an imperative: keep the wording
    elif (m := _SOUNDS.match(s)) is not None:
        s = f"Avoid sounding {m.group(1) or ''}{m.group(2)}"
    elif (m := _TWO_COMPARATIVES.match(s)) is not None:
        s = f"Make it {m.group(1)[0].lower()}{m.group(1)[1:]} and {m.group(2)[0].lower()}{m.group(2)[1:]}"
    elif (m := _BARE_COMPARATIVE.match(s)) is not None:
        s = "Make it " + s[0].lower() + s[1:]
    elif _WANT_IT.match(s):
        s = "Make it " + _WANT_IT.sub("", s).strip()
    elif (m := _NEEDS_BE.match(s)) is not None:
        s = "Make it " + m.group("c")  # "this needs to be more formal"
    if s.count("(") > s.count(")"):
        s = s[: s.rindex("(")]  # a clause cut in the middle of a parenthesis: keep what came before it
    s = s.strip(" ,;:-")
    s = _TRAILING.sub("", s).strip(" ,;:-")
    if len(s.split()) < 2:
        return None
    return _cap(s) + "."


# ---------------------------------------------------------------- analysis of a conversation

_QUOTE_RE = re.compile(
    r"\"([^\"]{2,80})\"|“([^”]{2,80})”|‘([^’]{2,80})’|"
    r"(?<![\w'])'(?=\S)([^']{2,80}?)(?<=\S)'(?!\w)"
)
_SHORTEN = re.compile(
    r"\b(?:short|shorter|shorten|brief|briefer|concise|tighter|tighten|trim|wordy|verbose|lengthy|long|"
    r"rambling|padded|succinct|snappy|punchier)\b",
    re.I,
)
_LENGTHEN = re.compile(r"\b(?:longer|more detail\w*|expand|fuller|more thorough)\b", re.I)
_BAN = re.compile(r"\b(?:don'?t|do not|never|stop|avoid|no|without|drop|remove|cut|skip|ditch|lose|delete)\b", re.I)


def quoted_phrases(text: str) -> list[str]:
    return [next(g for g in m.groups() if g) for m in _QUOTE_RE.finditer(text)]


@dataclass
class TurnCorrection:
    index: int
    score: int
    cues: list[str]
    rules: list[str]
    pairs: list[Pair | None]
    sure: list[bool] | None = None  # per rule: True when the shape was unambiguous (None: not recorded)
    covered: list[str] | None = None  # the sentences of the turn that produced a rule
    standing: list[bool] | None = (
        None  # per rule: stated as a standing rule ("my rules:" list, "always ... from now on")
    )
    sources: list[str] | None = None  # per rule: the sentence of the turn it was read from


def _truncate(text: str, n: int = 200) -> str:
    text = " ".join(text.split())
    if len(text) <= n:
        return text
    cut = text[:n].rsplit(" ", 1)[0].rstrip(",;:- ")
    return cut + "..."


def _words(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9']+", s.lower()))


def _jac(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def _sentences_of(text: str) -> list[str]:
    return split_sentences(text) or [text]


_WORD_LIMIT = re.compile(r"\b(\d+)\s+words?\b", re.I)
_NOX_RULE = re.compile(
    rf"^(?:(?:no|without|skip|lose|cut|ditch|drop|remove|delete)|(?:do not|don't|never|avoid|stop)"
    rf"(?:\s+(?:using|use|include|including|add|adding|write|writing|put|putting))?)"
    rf"\s+(?:the\s+|any\s+|all\s+|those\s+|these\s+)?({_NOX_NOUN})\b",
    re.I,
)
# What each "no <thing>" rule bans, and how to see that thing in a draft. A banned thing we cannot
# detect gives no example at all: we cannot show that it was present and then removed.
_FEATURES: list[tuple[re.Pattern[str], re.Pattern[str]]] = [
    (
        re.compile(r"emoji|emoticon", re.I),
        re.compile("[\U0001f300-\U0001faff\u2600-\u27bf\u2b50\u2705\u2728]|[:;]-?[)(DP]"),
    ),
    (re.compile(r"exclamation", re.I), re.compile(r"!")),
    (re.compile(r"hashtag", re.I), re.compile(r"#\w")),
    (re.compile(r"dash", re.I), re.compile("[\u2014\u2013]")),
    (re.compile(r"bullet", re.I), re.compile(r"(?m)^\s*(?:[-*\u2022]|\d+[.)])\s")),
    (re.compile(r"\bbold\b", re.I), re.compile(r"\*\*|__")),
    (re.compile(r"\bcaps\b", re.I), re.compile(r"\b[A-Z]{4,}\b")),
    (re.compile(r"ellips", re.I), re.compile(r"\.\.\.|\u2026")),
]


def _map_sentence(src: list[str], i: int, dst: list[str]) -> str:
    """The sentence of `dst` in the same relative position as `src[i]`."""
    j = round(i * (len(dst) - 1) / max(len(src) - 1, 1))
    return dst[min(max(j, 0), len(dst) - 1)]


def _aligned(before: str, after: str, phrases: list[str]) -> tuple[str, str] | None:
    """Pick the sentence of `after` holding a required phrase, and the sentence in the same place before."""
    a_sents, b_sents = _sentences_of(after), _sentences_of(before)
    for i, s in enumerate(a_sents):
        if any(p.lower() in s.lower() for p in phrases):
            return _truncate(_map_sentence(a_sents, i, b_sents)), _truncate(s)
    return None


_MIN_SENTENCE_SIMILARITY = 0.2  # word overlap needed to call two sentences "the same sentence, rewritten"


def _removed_pair(before: str, after: str, found: re.Pattern[str] | list[str]) -> Pair | None:
    """Sentence of `before` holding the banned thing, paired with the sentence in the same place after."""

    def has(sent: str) -> bool:
        if isinstance(found, list):
            return any(p.lower() in sent.lower() for p in found)
        return bool(found.search(sent))

    b_sents, a_sents = _sentences_of(before), _sentences_of(after)
    i = next((k for k, sent in enumerate(b_sents) if has(sent)), None)
    if i is None:
        return None
    mapped = _map_sentence(b_sents, i, a_sents)
    in_place = len(a_sents) == len(b_sents) or (i == 0 and a_sents[0] == mapped)
    # a one-word swap ("Hey." -> "Hi.") is a pair; a long sentence against a few words, or two sentences that share
    # almost nothing, is not one text rewritten into another ("... leverage the synergy ..." / "Churn 2.1%.")
    whole_sentence = isinstance(found, list) and any(
        len(p.split()) >= 0.6 * len(b_sents[i].split()) for p in found if p.lower() in b_sents[i].lower()
    )  # the banned phrase is the sentence ("I hope this finds you well.") and "Hello." replaces it
    short_swap = (
        isinstance(found, list)
        and len(mapped.split()) <= 4
        and in_place
        and (len(b_sents[i].split()) <= 4 or whole_sentence)
    )
    too_short = len(mapped.split()) < 4 and len(b_sents[i].split()) >= 6 and not short_swap
    if (_jac(_words(b_sents[i]), _words(mapped)) < _MIN_SENTENCE_SIMILARITY and not short_swap) or too_short:
        # a deleted or moved sentence maps to an unrelated one: show whole drafts, if they are one text rewritten
        whole = Pair(_truncate(before), _truncate(after))
        return whole if _one_text(whole) else None
    return Pair(_truncate(b_sents[i]), _truncate(mapped))


def _one_text(pair: Pair) -> bool:
    """Two drafts that share enough words (against the shorter one) and have a "write" side of at least a clause."""
    wb, wa = _words(pair.before), _words(pair.after)
    return len(pair.after.split()) >= 4 and len(wb & wa) / max(min(len(wb), len(wa)), 1) >= _MIN_SENTENCE_SIMILARITY


def _signoff_pair(before: str, after: str, rule_text: str) -> Pair | None:
    got = structured_rules(rule_text)
    if not got:
        return None
    value = " ".join(got[0].value.lower().split())

    def tail(t: str) -> str:
        """The closing paragraph of a draft (its last two lines at most)."""
        paras = [p for p in re.split(r"\n\s*\n", t.rstrip()) if p.strip()]
        lines = [ln.strip() for ln in (paras[-1] if paras else "").split("\n") if ln.strip()]
        return " ".join(lines[-2:])

    a_tail = tail(after)
    if value not in " ".join(a_tail.lower().split()) or not has_signoff(before):
        return None
    b_tail = tail(before)
    if not b_tail or " ".join(b_tail.lower().split()) == " ".join(a_tail.lower().split()):
        return None
    return Pair(_truncate(b_tail), _truncate(a_tail))


def _limit_pair(before: str, after: str, rule_text: str) -> Pair | None:
    got = structured_rules(rule_text)
    if not got:
        return None
    if not got[0].value.isdigit():
        return None  # "No word limit.": nothing to show
    n, unit = int(got[0].value), got[0].group.split(":", 1)[1]
    if unit in ("hashtags", "emojis"):
        pat = re.compile(r"#\w+") if unit == "hashtags" else _FEATURES[0][1]
        have = lambda t: len(pat.findall(t))  # noqa: E731
    elif unit == "sentences":
        have = lambda t: len(split_sentences(t) or [t])  # noqa: E731
    elif unit == "words":
        have = lambda t: len(t.split())  # noqa: E731
    elif unit == "characters":
        have = lambda t: len(" ".join(t.split()))  # noqa: E731
    elif unit == "lines":
        have = lambda t: len([x for x in t.split("\n") if x.strip()])  # noqa: E731
    else:
        return None
    if have(after) > n or have(before) <= n:
        return None  # the next draft is not within the limit, or the old one already was
    return Pair(_truncate(before), _truncate(after))


def build_pair(before: str, after: str, rule_text: str) -> Pair | None:
    """A before/after example for ONE rule, only if the next assistant turn plausibly complies."""
    kind, _group = kind_of(rule_text)
    if kind in ("spelling", "person", "lift"):
        return None  # we cannot show these in a before/after excerpt without guessing
    if kind == "signoff":
        return _signoff_pair(before, after, rule_text)
    if kind == "replace":
        x, _, y = structured_rules(rule_text)[0].value.partition(">")
        b_low, a_low = " ".join(before.split()).lower(), " ".join(after.split()).lower()
        if x.lower() not in b_low or y.lower() not in a_low or x.lower() in a_low:
            return None
        return _removed_pair(strip_signoff(before), strip_signoff(after), [x])
    before, after = strip_signoff(before), strip_signoff(after)  # examples never carry a business's sign-off
    b_norm, a_norm = " ".join(before.split()), " ".join(after.split())
    if not b_norm or not a_norm:
        return None
    near_identical = _jac(_words(b_norm), _words(a_norm)) >= 0.9  # only matters for generic examples
    quoted = quoted_phrases(rule_text)
    banned = quoted if _BAN.search(rule_text) else []
    required = [] if banned else quoted
    if banned:
        if not any(p.lower() in b_norm.lower() for p in banned):
            return None  # the phrase was not in the draft being corrected, so no example
        if any(p.lower() in a_norm.lower() for p in banned):
            return None  # the next draft still contains it: not compliant
    if required and not any(p.lower() in a_norm.lower() for p in required):
        return None
    if kind == "limit":
        return _limit_pair(before, after, rule_text)
    limit = _WORD_LIMIT.search(rule_text)
    if limit and re.search(r"\b(?:under|below|max|at most|no more than|within|less than|fewer than)", rule_text, re.I):
        if len(after.split()) > int(limit.group(1)):
            return None
    elif _SHORTEN.search(rule_text) and not _LENGTHEN.search(rule_text) and len(a_norm) >= len(b_norm):
        return None  # "too long", "shorter", "wordy", ...: the next draft must actually be shorter
    elif _LENGTHEN.search(rule_text) and not _SHORTEN.search(rule_text) and len(a_norm) <= len(b_norm):
        return None  # "longer", "more detail": the next draft must actually be longer
    if banned:
        return _removed_pair(before, after, banned)
    nox = _NOX_RULE.match(rule_text.strip())
    if nox:
        feature = next((det for rule_re, det in _FEATURES if rule_re.search(nox.group(1))), None)
        if feature is None or not feature.search(before) or feature.search(after):
            return None
        return _removed_pair(before, after, feature)
    if required:
        al = _aligned(before, after, required)
        return Pair(*al) if al else None
    if near_identical:
        return None  # the next draft barely changed: nothing was learned from it
    return Pair(_truncate(before), _truncate(after))


_CONTENT_CHANGE = re.compile(
    r"^(?:change|replace|swap|switch|make)\s+(?:['\"‘“].{1,40}?['\"’”]|the\s+[\w ]{1,30}?)\s+(?:to|into|with|for)\b",
    re.I,
)
_CONTENT_REMOVE = re.compile(
    r"^(?:remove|delete|cut|drop|take out|lose)\s+(?:the\s+|that\s+|this\s+)?(?:bit|part|line|paragraph|sentence|"
    r"section|mention|reference|bullet|point|last|first)\b.*\b(?:about|on|where|with|saying|that|of)\b",
    re.I,
)
_ONE_OFF = re.compile(
    r"\b(?:yet|for now|this time|just this once|right now|today|tomorrow|tonight|this week|next week)\b|"
    r"[£$€]\s?\d|\b\d{1,2}(?:st|nd|rd|th)\b|\b(?:january|february|march|april|may|june|july|august|september|october|"
    r"november|december)\s+\d{1,2}\b|\brename\b|\bfile ?names?\b|"
    r"\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)s?\b|\bthis one\b|\b(?:she|he)(?:'s|'d)?\b",
    re.I,
)


_CONTENT_INSTEAD = re.compile(r"^instead of\b.+\b(?:say|write|use|put)\b", re.I)


def is_content_edit(sentence: str) -> bool:
    """A one-off edit to the draft in hand ("Change 'Mum' to 'Mam'", "Don't mention the price yet"), not a style rule."""
    s = strip_fillers(" ".join(sentence.split()))
    return bool(_CONTENT_CHANGE.match(s) or _CONTENT_REMOVE.match(s) or _CONTENT_INSTEAD.match(s) or _ONE_OFF.search(s))


_IMPERATIVE = re.compile(
    r"^(?:always|use|keep|stick to|go with|prefer|address|refer to|mention|include|add|sound)\b", re.I
)


_STANDING = re.compile(
    r"(?<!\bsay )(?<!\buse )(?<!\bwrite )(?<!\bsaying )(?<!\busing )(?<!\bwith )(?<!\bword )(?<!\bphrase )(?<!['\"\u2018\u201c])"
    r"\b(?:from now on|going forward|from here on|henceforth)\b|\b(?:no longer|any\s?more|switch(?:ed|ing)?\s+to)\b|"
    r"^\W*always\b|\b(?:please|pls|do|you)\s+always\s+(?:say|use|open|start|begin|sign|write|keep|include|put|end|make|call)\b|"
    r"(?<!right )(?<!for )(?<!just )(?<!by )(?<!until )(?<!up to )(?<!^)\bnow\b(?!\s*(?:please\s*)?[?])",
    re.I,
)
_TOO_MANY = re.compile(r"^Avoid (?:being )?too (?:many|much) (?P<n>.+)\.$", re.I)


_BARE_VERB = re.compile(r"^(?:don'?t|dont|do not|never|please)\s+(?:use|say|write|do|type)\.?$", re.I)


_OPENING_STANDING = re.compile(r"\bfrom now on\b", re.I)
_OPENING_ALWAYS = re.compile(r"\b(?:always|never)\b", re.I)


def _opening_standing(sentence: str) -> bool:
    """In the opening request of a chat only "always ... from now on" counts: the request is mostly about the task."""
    return bool(_OPENING_STANDING.search(sentence) and _OPENING_ALWAYS.search(sentence))


# "Going forward, sign off with ...": the splitter cuts the lead-in off as a sentence of its own
_LEAD_STANDING = re.compile(r"^\W*(?:from now on|going forward|from here on|henceforth|in future)\W*$", re.I)


def is_standing(sentence: str) -> bool:
    """A sentence that says the rule is for good or that it replaces an earlier one: "from now on", "going forward",
    "always say ...", "switched to ...", "no longer ...", "... now". Together with the "my rules" list, the only way
    a single mention is trusted enough to be pre-ticked, and the only way a single later chat replaces a rule that
    was said before (otherwise a rule needs two later chats). A sentence that applies to one draft only is never
    standing: it states no rule at all."""
    from .rulekinds import lift_rule

    return (bool(_STANDING.search(sentence)) or bool(lift_rule(sentence))) and not suspends(sentence)


_CASED_VALUE = re.compile(r"^(?P<h>Sign off with|Open with) '(?P<v>[^']+)'(?P<t>\.)$")


def _draft_case(rule: str, draft: str) -> str:
    """A dictated or lower-case sign-off or greeting takes the casing the draft has: "kind regards, acme removals"
    becomes the draft's "Kind regards, Acme Removals"."""
    m = _CASED_VALUE.match(rule)
    if m is None or not draft:
        return rule
    v = m.group("v")
    flat = re.sub(r"\s+", " ", draft)
    hit = re.search(re.escape(v).replace(r"\ ", " "), flat, re.I)
    if hit is None or hit.group(0) == v:
        return rule
    return f"{m.group('h')} '{hit.group(0)}'{m.group('t')}"


def _extract(sents: list[SentenceScore], prev: str = "") -> tuple[list[tuple[str, bool, bool, str]], list[str]]:
    """Every rule a correcting turn states, in order, each with two flags: True when its shape was unambiguous,
    and True when it was stated as a standing rule. Structured rules (bans, sign-offs, limits, spelling, person,
    formatting) come from rulekinds; the rest from the tone patterns; a plain imperative that carries no corrective
    wording is kept too, because the turn as a whole is already a correction. A sentence that suspends a rule or
    applies to this draft only ("this time", "you don't need to ...") states no rule."""
    out: list[tuple[str, bool, bool, str]] = []  # (rule, sure, standing, the sentence it came from)
    covered: list[str] = []  # sentences that produced a rule
    in_ban = False
    context = any(
        structured_rules(x.text, False, prev, False, " ".join(y.text for y in sents[:i])) for i, x in enumerate(sents)
    )  # a turn that states a rule: bare "no X" too
    hold = False  # a bare "For this one only," / "Just here," clause covers the clause after it
    mark = 0
    for i, s in enumerate(sents):
        just_added, mark = len(out) - mark, len(out)
        if hold or suspends(s.text):
            if suspends(s.text) and len(s.text.split()) <= 5 and not hold:
                # a short clause that only says "this once" covers the clause before it ("No emojis, just here.")
                # and the one after it ("For this one only, keep it under 50 words.")
                if just_added and not sents[i - 1].text.rstrip().endswith((".", "!", "?")):
                    del out[len(out) - just_added :]
                    mark = len(out)
                hold = not s.text.rstrip().endswith((".", "!", "?"))
            else:
                hold = False
            in_ban = False
            continue
        lead = i > 0 and bool(_LEAD_STANDING.match(sents[i - 1].text))
        found = structured_rules(s.text, in_ban, prev, context, " ".join(y.text for y in sents[:i]))
        if (
            found
            and any(r.kind in TERM_KINDS and r.value != "none" for r in found)
            and not any(r.kind == "lift" or r.value == "none" for r in found)
        ):
            # fail closed: a sentence that names a term next to release-type language ("the ban on 'X' is over",
            # "'X' doesn't bother me any more") is never support for a rule, even when its shape reads as one. A
            # limit with a number ("you can use emojis but three at most") is a new limit, not a release.
            kept = [r for r in found if r.kind not in TERM_KINDS or (r.kind == "limit" and r.value.isdigit())]
            if len(kept) < len(found) and release_language(
                without_terms(s.text, found), soft=all(r.kind != "replace" for r in found)
            ):
                found = kept
                if not found:  # not covered: `topics` files the sentence in the history of the term it names
                    in_ban = False
                    continue
        if found:
            in_ban = any(r.kind == "ban" for r in found)
            covered.append(s.text)
            for r in found:
                text = _draft_case(r.text, prev)
                if text not in [o[0] for o in out]:
                    out.append((text, r.sure, is_standing(s.text) or lead, s.text))
            continue
        in_ban = False
        r = None
        reasonless = strip_tone_reason(s.text)
        if refers_to_earlier_words(s.text) or is_content_edit(reasonless):
            continue
        if s.action >= 2:
            r = normalise_rule(reasonless)
        elif s.score == 0 and _IMPERATIVE.match(s.text) and len(s.text.split()) >= 3 and not s.text.endswith("?"):
            r = normalise_rule(s.text) or None
        if r:
            covered.append(s.text)
        if r and _BARE_VERB.match(r):
            r = None  # "Dont use.": the object was in a clause that was cut off
        if r and r not in [o[0] for o in out]:
            out.append((r, False, is_standing(s.text) or lead, s.text))
    # "too many hashtags, max 3": the limit says it; "Avoid too many hashtags." would only repeat it as a tone rule
    limits = {kind_of(o[0])[1].split(":", 1)[-1] for o in out if kind_of(o[0])[0] == "limit"}
    if limits:
        out = [
            o for o in out if not ((m := _TOO_MANY.match(o[0])) and _canon_noun(countable_in(m.group("n"))) in limits)
        ]
    return out, covered


def _canon_noun(noun: str) -> str:
    return canon_unit(noun) if noun else ""


def extract_turn_rules_ex(sents: list[SentenceScore], prev: str = "") -> list[tuple[str, bool]]:
    return [(o[0], o[1]) for o in _extract(sents, prev)[0]]


def extract_turn_rules(sents: list[SentenceScore], prev: str = "") -> list[str]:
    return [t for t, _ in extract_turn_rules_ex(sents, prev)]


_RULES_HEAD = re.compile(r"\b(?:rules|guidelines|style guide|house style|preferences|ground rules)\b", re.I)
_RULE_BULLET = re.compile(r"^\s*(?:[-*\u2022]|\d{1,2}[.)])\s+(?P<t>.+?)\s*$")
# "here are the rules: no exclamation marks, American spelling, and keep it under 200 words." (dictated or typed)
_INLINE_RULES = re.compile(
    r"\b(?:rules|guidelines|style guide|house style|ground rules)\s*(?::|\bcolon\b)\s*(?P<l>[^\n]{3,400})", re.I
)
_LIST_SPLIT = re.compile(
    r"\s*(?:,|;)\s*(?:and\s+)?|\s+and\s+(?=(?:keep|no|use|sign|open|start|never|always|don'?t|max|at most|under|british|"
    r"american|uk)\b)",
    re.I,
)


def _inline_rules(text: str) -> list[str]:
    """The clauses of a rules list written on one line: the text after "rules:" up to the end of its sentence."""
    m = _INLINE_RULES.search(text)
    if m is None:
        return []
    body = re.split(r"(?<=[a-z0-9])[.!?](?:\s|$)", m.group("l"), maxsplit=1)[0]
    return [c.strip(" .") for c in _LIST_SPLIT.split(body) if c and c.strip(" .")]


def _rules_list(turn: Turn) -> list[tuple[str, bool, str]]:
    """Rules a user states up front: a message with a "my rules" head and bullet lines, or "the rules:" followed by
    a list on one line. Only unambiguous structured rules (bans, sign-offs, limits, spelling, person, formatting)
    are taken from the list."""
    text = turn.text
    if len(text) > MAX_TURN_CHARS or not _RULES_HEAD.search(text):
        return []
    text = despeak(text)
    bullets = [m.group("t") for line in text.split("\n") if (m := _RULE_BULLET.match(line))]
    if len(bullets) < 2:
        bullets = _inline_rules(text)
    if len(bullets) < 2:
        return []
    out: list[tuple[str, bool, str]] = []
    for i, b in enumerate(bullets):
        for r in structured_rules(b, False, "", False, " ".join(bullets[:i])):
            if r.text not in [t for t, _, _ in out]:
                out.append((r.text, r.sure, b))
    return out


def analyse(conv: Conversation, threshold: int = 3) -> tuple[list[TurnCorrection], int]:
    """Find correcting turns in a conversation. Returns (corrections, long turns skipped)."""
    turns: list[Turn] = conv.turns
    scores: dict[int, tuple[int, list[SentenceScore]]] = {}
    skipped_long = 0
    for i, t in enumerate(turns):
        if t.role != "human" or i == 0 or turns[i - 1].role != "assistant":
            continue
        total, sents, too_long = score_turn(t.text, turns[i - 1].text)
        if too_long:
            skipped_long += 1
        scores[i] = (total, sents)
    found: list[TurnCorrection] = []
    listed = _rules_list(turns[0]) if turns and turns[0].role == "human" else []
    if listed:
        found.append(
            TurnCorrection(
                0,
                6,
                ["rules_list"],
                [t for t, _, _ in listed],
                [None] * len(listed),
                [f for _, f, _ in listed],
                None,
                [True] * len(listed),
                [b for _, _, b in listed],
            )
        )
    if turns and turns[0].role == "human" and not listed:  # "From now on always ..." inside the opening request
        stand = [x for x in split_sentences(clean_turn(turns[0].text)) if _opening_standing(x)]
        if stand:
            ex0, _ = _extract(score_turn(" ".join(stand), "")[1], "")
            ex0 = [e for e in ex0 if e[2]]
            if ex0:
                found.append(
                    TurnCorrection(
                        0,
                        6,
                        ["standing"],
                        [t for t, _, _, _ in ex0],
                        [None] * len(ex0),
                        [f for _, f, _, _ in ex0],
                        None,
                        [True] * len(ex0),
                        [x for _, _, _, x in ex0],
                    )
                )
    for i, (total, sents) in scores.items():
        if total < threshold:
            continue
        ex, covered = _extract(sents, turns[i - 1].text)
        accepted = turns[i + 1].text if i + 1 < len(turns) and turns[i + 1].role == "assistant" else ""
        if accepted:  # a dictated or lower-case sign-off or greeting takes the casing of the draft that used it
            ex = [(_draft_case(t, accepted), a, b, c) for t, a, b, c in ex]
        rules = [t for t, _, _, _ in ex]
        cues = sorted({c for s in sents for c in s.cues})
        pairs: list[Pair | None] = [None] * len(rules)
        after_i = i + 1
        follow_up_correction = (i + 2) in scores and scores[i + 2][0] >= threshold
        if rules and after_i < len(turns) and turns[after_i].role == "assistant" and not follow_up_correction:
            pairs = [build_pair(turns[i - 1].text, turns[after_i].text, r) for r in rules]
        found.append(
            TurnCorrection(
                i,
                total,
                cues,
                rules,
                pairs,
                [f for _, f, _, _ in ex],
                covered,
                [st for _, _, st, _ in ex],
                [src for _, _, _, src in ex],
            )
        )
    return found, skipped_long


# ---------------------------------------------------------------- the recurrence guarantee

_RULE_SHAPE = re.compile(
    r"^(?:please\s+)?(?:never|don'?t|do not|dont|no|always|stop|avoid|use|keep|sign|open|start|begin|end|close|only|"
    r"max|maximum|at most|drop|skip|ban|ditch|lose|cut|remove|sound|speak|stick|go with|prefer|less|more|nothing|not)\b",
    re.I,
)
# verbs that are rules in a correction ("write it shorter") but only tasks in a first message ("write an email")
_RULE_SHAPE_REPLY = re.compile(
    r"^(?:please\s+)?(?:write|make|say|put|add|include|mention|try|be|call|address|refer)\b", re.I
)
# a later turn that says something else than a style remark: a go-ahead, a follow-up task, an acknowledgement
_REPLY_TASK = re.compile(
    r"^(?:ok(?:ay)?|sure|fine|cool|got it|sounds good|go ahead|continue|try again|again|now|next|then|and|also|but|so|"
    r"can you|could you|would you|will you|do you|is it|are you|what|why|how|where|when|who|which|here|this is|that is|"
    r"it is|i think|i'?m|i am|i have|i need|i want|i'?d|i would|i'?ll|let'?s|send|share|show|tell|give|list|translate)\b",
    re.I,
)
MAX_RULE_WORDS = 25


def sentence_key(sentence: str) -> str:
    """Identity of a sentence for counting how many chats it appears in: lower case, no punctuation or fillers."""
    t = strip_fillers(" ".join(sentence.split())).lower()
    return " ".join(re.findall(r"[a-z0-9À-ɏ']+", re.sub(r"[-‐-―]", " ", t)))


def unsuspended(sents: list[str]) -> list[str]:
    """The sentences that are not a one-off: not one that suspends a rule ("this time", "you don't need to ..."), and
    not the clause beside a bare "For this one only," / "No emojis, just here." (split_sentences cuts at commas)."""
    out: list[str] = []
    hold = False
    for i, x in enumerate(sents):
        if hold or suspends(x):
            if suspends(x) and len(x.split()) <= 5 and not hold:
                if out and out[-1] is sents[i - 1] and not sents[i - 1].rstrip().endswith((".", "!", "?")):
                    out.pop()
                hold = not x.rstrip().endswith((".", "!", "?"))
            else:
                hold = False
            continue
        out.append(x)
    return out


def rule_sentences(conv: Conversation) -> list[str]:
    return [x for _, x in rule_sentences_at(conv)]


def rule_sentences_at(conv: Conversation) -> list[tuple[int, str]]:
    """Every sentence a human wrote in this chat that has the shape of a rule: an instruction (starts with
    never, don't, no, always, use, keep, ...) of 2 to 25 words that is not a question or praise. Each comes with
    the index of the turn it was written in."""
    out: list[tuple[int, str]] = []
    for n, t in enumerate(conv.turns):
        if t.role != "human" or len(t.text) > MAX_TURN_CHARS:
            continue
        sents = split_sentences(clean_turn(t.text))
        if any(_PRAISE.match(_NO_LEAD.sub("", x)) for x in sents):
            sents = [x for x in sents if not _PRAISE.match(_NO_LEAD.sub("", x))]
        for x in unsuspended(sents):
            core = strip_fillers(x)
            if (
                not suspends(x)
                and not refers_to_earlier_words(x)
                and 2 <= len(core.split()) <= MAX_RULE_WORDS
                and not is_pure_question(core)
                and not core.endswith("?")
                and (
                    _RULE_SHAPE.match(core)
                    or (n > 0 and _RULE_SHAPE_REPLY.match(core))
                    or (n > 0 and len(core.split()) >= 3 and not _REPLY_TASK.match(core))
                )
            ):
                out.append((n, x))
    return out


def fallback_rule(sentence: str) -> str:
    """The rule a recurring sentence becomes when nothing more specific read it: its own wording, tidied."""
    r = normalise_rule(sentence)
    if r:
        return r
    t = " ".join(strip_fillers(" ".join(sentence.split())).split()).rstrip(".!? ")
    return _cap(t) + "."
