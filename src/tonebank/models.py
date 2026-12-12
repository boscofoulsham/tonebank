from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Turn:
    role: str  # "human" or "assistant"
    text: str
    ts: datetime | None = None


@dataclass
class Conversation:
    id: str
    title: str
    created: datetime | None
    turns: list[Turn]
    source: str  # "claude.ai", "claude-code" or "transcript"
    origin: str = ""


@dataclass
class Pair:
    before: str
    after: str


@dataclass
class Statement:
    """One rule-like statement the user made, with where and when. Nothing is merged, dropped or judged."""

    id: str
    scope: str
    topic: str  # the heading it is filed under (see `topics`)
    task: str  # the kind of writing the chat was about: email, social, code, docs or general
    rule: str  # the rule as a sentence that can be built into a skill (tidied, redacted)
    quote: str  # the user's own words: an exact piece of the message (redacted)
    date: str  # YYYY-MM-DD or ""
    title: str  # conversation title (redacted)
    conv_id: str
    when: tuple  # sort key: undated statements come last, in the order they were read
    kind: str = "rule"  # rule: a rule was read from it; mention: it talks about a topic without a rule shape
    sure: bool = False  # the rule had an unambiguous shape
    listed: bool = False  # stated in a rules list or as "from now on ..."
    pair: Pair | None = None
    recurrence: int = 1  # chats in the same scope and topic that state this same rule
    checked: bool = False
