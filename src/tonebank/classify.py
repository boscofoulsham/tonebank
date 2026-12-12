"""Task type and scope assignment for a conversation."""

from __future__ import annotations

import re

from .config import UNSCOPED, Config
from .models import Conversation
from .textfold import ascii_letters, spellings

TEXT_CAP = 10000  # classify on the first 10,000 characters: enough signal, and keeps huge chats fast

TASKS = ["email", "social", "code", "docs", "general"]

_TASK_WORDS: dict[str, re.Pattern[str]] = {
    "email": re.compile(
        r"\b(?:e-?mails?|subject line|inbox|regards|sincerely|dear|follow-?up|cold email|newsletters?|"
        r"reply to|cc|bcc|sign-?off|greeting)\b",
        re.I,
    ),
    "social": re.compile(
        r"\b(?:posts?|tweets?|linkedin|instagram|facebook|tiktok|captions?|hashtags?|threads?|"
        r"social media|reels?|stories|bio)\b",
        re.I,
    ),
    "code": re.compile(
        r"(?:\b(?:function|bug|python|javascript|typescript|stack trace|pull request|repo|refactor|"
        r"commit|compile|compiler|unit tests?|api|endpoint|variable|script|cli|exception|"
        r"npm|pip|git)\b|```|\bdef \w+\(|"
        r"\bclass\s+[A-Za-z_]\w*\s*(?:\(|:|\{|extends\b|implements\b))",  # "class" alone is a yoga class too
        re.I,
    ),
    "docs": re.compile(
        r"\b(?:documentation|readme|report|proposal|memo|policy|document|guide|white ?paper|spec|"
        r"handbook|manual|faq|sop|procedure|contract|terms|agreement|engagement letter|legal|clause|clauses)\b",
        re.I,
    ),
}


def _text(conv: Conversation) -> str:
    return "\n".join(t.text for t in conv.turns)[:TEXT_CAP]


_GREETING_START = re.compile(
    r"^(?:hi|hello|hey|hiya|dear|good (?:morning|afternoon)|morning)\b[^\n]{0,40}[,!]?\s*$", re.I
)


_SIGNOFF_LINE = re.compile(
    r"^\s*(?:thanks|thank you|many thanks|cheers|best|kind regards|warm regards|best regards|regards|"
    r"best wishes|warm wishes|warmest wishes|warmest regards|yours (?:sincerely|faithfully)|all the best|"
    r"sincerely|speak soon|talk soon|take care)\b[ ,!.]*(?:[\w&'\[\]-]+(?: [\w&'\[\]-]+){0,3})?[.!]?\s*$",
    re.I,
)
_SIGNOFF_TAIL = re.compile(
    r"(?:^|(?<=[.!?]))\s*(?i:thanks|thank you|many thanks|cheers|best|kind regards|warm regards|best regards|"
    r"regards|best wishes|warm wishes|warmest wishes|yours (?:sincerely|faithfully)|all the best|sincerely),"
    r"?\s+[A-Z][\w&'\[\]-]*(?:\s+[A-Z][\w&'\[\]-]*){0,2}[.!]?\s*(?:\.\.\.)?$"
)


def has_signoff(text: str) -> bool:
    """True if the (possibly whitespace-collapsed or truncated) text ends with a sign-off."""
    t = " ".join(text.split())
    return bool(_SIGNOFF_TAIL.search(t)) or any(_SIGNOFF_LINE.match(x) for x in text.split("\n")[1:])


def _email_shaped(conv: Conversation) -> int:
    """Assistant drafts that open with a greeting line and close with a sign-off: email, whatever the words."""
    n = 0
    for t in conv.turns:
        if t.role != "assistant":
            continue
        lines = [x.strip() for x in t.text.strip().split("\n") if x.strip()]
        if len(lines) >= 3 and _GREETING_START.match(lines[0]) and has_signoff(t.text):
            n += 1
    return n


def classify_task(conv: Conversation) -> str:
    """Pick the task type with most keyword hits (title counts triple); 'general' if fewer than 2."""
    text = _text(conv)
    best, best_n = "general", 1
    for task in ("email", "social", "code", "docs"):
        pat = _TASK_WORDS[task]
        n = len(pat.findall(text)) + 3 * len(pat.findall(conv.title))
        if task == "email":
            n += 3 * _email_shaped(conv)
        if n > best_n:
            best, best_n = task, n
    return best


# words that make a capitalised or lower-case keyword a business name ("Acorn crew", "acorn catering")
_BUSINESS_AFTER = re.compile(
    r"\s+(?:team|crew|staff|gang|ltd|limited|co\b|company|studio|catering|caterers|services|group|hq|shop|store)",
    re.I,
)
_SENTENCE_END = re.compile(r"(?:^|[.!?:]\s*|\n\s*(?:[-*\u2022]\s*)?|[\"'(\u201c]\s*)$")


def _plain(s: str) -> str:
    """Accents dropped and letters such as ø and ł transliterated ("Østby" matches "Ostby")."""
    return ascii_letters(s)


def keyword_hits(kw: str, text: str, title: str, proper: bool = False) -> int:
    """How often a scope keyword counts in a chat: whole words, case-insensitive, the title three times. With
    `proper` (the keyword is also an ordinary word, like "Acorn"), only a use as a name counts: capitalised as
    written and not just starting a sentence, or followed by a business word ("Acorn crew", "acorn catering"),
    or in the title in its written case."""
    forms = spellings(kw)  # a name with đ is also typed with dj, one with ü also with ue
    kw, text, title = forms[0], _plain(text), _plain(title)
    alt = "(?:" + "|".join(re.escape(f) for f in forms) + ")"
    if not proper:
        pat = re.compile(r"(?<!\w)" + alt + r"(?!\w)", re.I)
        return len(pat.findall(text)) + 3 * len(pat.findall(title))
    exact = re.compile(r"(?<!\w)" + alt + r"(?!\w)")
    n = 3 * len(exact.findall(title))
    for m in re.finditer(r"(?<!\w)" + alt + r"(?!\w)", text, re.I):
        written = m.group(0) in forms
        if _BUSINESS_AFTER.match(text[m.end() :]) or (written and not _SENTENCE_END.search(text[: m.start()][-4:])):
            n += 1
    return n


def matching_scopes(conv: Conversation, cfg: Config) -> set[str]:
    """Every configured scope whose keywords appear in the chat (a chat can name more than one business)."""
    text = _text(conv)
    return {
        name
        for name, kws in cfg.scopes.items()
        if any(keyword_hits(kw, text, conv.title, name in cfg.proper_scopes) for kw in kws)
    }


def assign_scope(conv: Conversation, cfg: Config) -> str:
    """The configured scope with most keyword hits in the title (x3) and text. With scopes configured, a chat
    that matches none is `unscoped`: its rules are never built into a business skill or the default scope unless
    you move them. Without scopes, every chat is in the default scope."""
    if not cfg.scopes:
        return cfg.default_scope
    text = _text(conv)
    best, best_n = UNSCOPED, 0
    for name, kws in cfg.scopes.items():
        n = sum(keyword_hits(kw, text, conv.title, name in cfg.proper_scopes) for kw in kws)
        if n > best_n:
            best, best_n = name, n
    return best
