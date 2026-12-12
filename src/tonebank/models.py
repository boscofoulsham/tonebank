from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Turn:
    role: str  # "human" or "assistant"
    text: str
    ts: datetime | None = None
    uid: str = ""  # the message's own id in the export, when it has one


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
class Line:
    """One sentence the user wrote, or several identical ones. Nothing is judged: the line is the user's own words."""

    id: str
    scope: str
    text: str  # the sentence, exactly as written (redacted; runs of white space become one space)
    dates: list[str]  # one per time it was written, oldest first: YYYY-MM-DD, "YYYY-MM-DD (estimated)" or ""
    chats: list[str]  # the chat title of each of those times (redacted)
    when: tuple  # sort key of the last time it was written
    topic: str = ""  # a guess from topic words in the sentence, or ""
