"""Task type and scope assignment for a conversation."""

from __future__ import annotations

import re

from .config import UNSCOPED, Config
from .models import Conversation
from .rulekinds import has_signoff

TEXT_CAP = 10000  # classify on the first 10,000 characters: enough signal, and keeps huge chats fast

TASKS = ["email", "social", "code", "docs", "general"]

_TASK_WORDS: dict[str, re.Pattern[str]] = {
    "email": re.compile(
        r"\b(?:e-?mails?|subject line|inbox|regards|sincerely|dear|follow-?up|cold email|newsletter|"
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
        r"commit|compile|compiler|unit tests?|api|endpoint|variable|class|script|cli|exception|"
        r"npm|pip|git)\b|```|\bdef \w+\()",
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


def assign_scope(conv: Conversation, cfg: Config) -> str:
    """The configured scope with most keyword hits in the title (x3) and text. With scopes configured, a chat
    that matches none is `unscoped`: its rules are never built into a business skill or the default scope unless
    you move them. Without scopes, every chat is in the default scope."""
    if not cfg.scopes:
        return cfg.default_scope
    text = _text(conv)
    best, best_n = UNSCOPED, 0
    for name, kws in cfg.scopes.items():
        n = 0
        for kw in kws:
            pat = re.compile(r"(?<!\w)" + re.escape(kw) + r"(?!\w)", re.I)
            n += len(pat.findall(text)) + 3 * len(pat.findall(conv.title))
        if n > best_n:
            best, best_n = name, n
    return best
