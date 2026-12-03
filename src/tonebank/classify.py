"""Task type and scope assignment for a conversation."""

from __future__ import annotations

import re

from .config import Config
from .models import Conversation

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
        r"handbook|manual|faq|sop|procedure|contract|terms|agreement)\b",
        re.I,
    ),
}


def _text(conv: Conversation) -> str:
    return "\n".join(t.text for t in conv.turns)[:TEXT_CAP]


def classify_task(conv: Conversation) -> str:
    """Pick the task type with most keyword hits (title counts triple); 'general' if fewer than 2."""
    text = _text(conv)
    best, best_n = "general", 1
    for task in ("email", "social", "code", "docs"):
        pat = _TASK_WORDS[task]
        n = len(pat.findall(text)) + 3 * len(pat.findall(conv.title))
        if n > best_n:
            best, best_n = task, n
    return best


def assign_scope(conv: Conversation, cfg: Config) -> str:
    """The configured scope with most keyword hits in the title (x3) and text, else the default scope."""
    if not cfg.scopes:
        return cfg.default_scope
    text = _text(conv)
    best, best_n = cfg.default_scope, 0
    for name, kws in cfg.scopes.items():
        n = 0
        for kw in kws:
            pat = re.compile(r"(?<!\w)" + re.escape(kw) + r"(?!\w)", re.I)
            n += len(pat.findall(text)) + 3 * len(pat.findall(conv.title))
        if n > best_n:
            best, best_n = name, n
    return best
