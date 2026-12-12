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
    title_full: str = ""  # the title before it was cut: redact this, then cut it to `title_limit`
    title_limit: int = 0
    title_suffix: str = ""  # added after the cut (the Claude Code project folder)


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


def longest_copies(convs: list[Conversation]) -> list[Conversation]:
    """One conversation per id: of several copies of a chat (snapshots of it taken at different times) the one with the
    most text, the first when equal. Used where chats are counted or given a scope; nothing is dropped from the list."""
    best: dict[str, Conversation] = {}
    for c in convs:
        size = sum(len(t.text) for t in c.turns)
        if c.id not in best or size > sum(len(t.text) for t in best[c.id].turns):
            best[c.id] = c
    return list(best.values())
