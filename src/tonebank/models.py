from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


def whole_characters(s: str) -> str:
    """`s` without lone surrogates: half of an emoji, left where a program cut a text in the middle of one, cannot be
    written to a file, so each half becomes the replacement character (U+FFFD). Two halves side by side are joined."""
    if not any("\ud800" <= c <= "\udfff" for c in s):
        return s
    return s.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")


@dataclass
class Turn:
    role: str  # "human" or "assistant"
    text: str
    ts: datetime | None = None
    uid: str = ""  # the message's own id in the export, when it has one

    def __post_init__(self) -> None:
        self.text = whole_characters(self.text)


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
