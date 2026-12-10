from __future__ import annotations

from dataclasses import dataclass, field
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
class Occurrence:
    """One extracted rule sentence from one correcting turn."""

    text: str
    conv_id: str
    conv_title: str
    conv_date: str  # YYYY-MM-DD or ""
    scope: str
    task: str
    score: int
    cues: list[str] = field(default_factory=list)
    pair: Pair | None = None
    sure: bool = False  # the rule had an unambiguous shape (exact value, explicit phrasing)
    fallback: bool = False  # kept only because the same sentence recurs in other chats; no shape read it
    standing: bool = False  # stated as a standing rule: in a "my rules" list, or "always ... from now on"
    scoped: bool = False  # the sentence names its own kind of writing ("on social posts, at most 2 emojis")


@dataclass
class Candidate:
    id: str
    scope: str
    task: str
    text: str
    seen: int  # distinct conversations
    occurrences: int
    sources: list[tuple[str, str]]  # (title, date)
    examples: list[Pair]
    promoted: list[str] = field(default_factory=list)  # business scopes this rule was seen in, if promoted
    confidence: str = "low"  # high: stated as a standing rule, or the same value in 2+ conversations
    first: str = ""  # date of the oldest and of the newest chat that states it (YYYY-MM-DD, "" when undated)
    last: str = ""
    scoped: bool = False  # every sentence behind it names its own kind of writing
    standing: bool = False  # some chat stated it as a standing rule or a change ("from now on", "going forward")
    contested: str = ""  # a later sentence that may have taken the rule back (see retract); never pre-ticked
