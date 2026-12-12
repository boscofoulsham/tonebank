"""Readers for claude.ai exports, Claude Code session logs and plain transcripts.

Format sources (checked 3 Dec 2026):
- claude.ai export. How to export: https://support.claude.com/en/articles/9450526-how-can-i-export-my-claude-data
  That article does NOT document the file schema. The shape parsed here
  (conversations.json = array of {uuid, name, created_at, chat_messages[]}, each message with
  sender "human"/"assistant", `text` and/or `content[]` blocks of {type: "text", text}) comes from
  third-party importers that read real exports, e.g.
  https://docs.rs/pond-db/0.3.2/src/pond/adapter/claude_ai_export.rs.html
  It is unofficial and may change, so the parser is tolerant and skips what it does not understand.
  The help article says large exports may be split across several ZIP files, so several sources
  can be given and conversations are de-duplicated by uuid.
- Claude Code session JSONL (~/.claude/projects/<project>/<session>.jsonl): Anthropic does not publish
  a schema for it. Field names (type, message.role, message.content, isMeta, isSidechain,
  isCompactSummary, timestamp, sessionId) follow community write-ups, e.g.
  https://lin-guanguo.github.io/llm-memory-research/agent-cli/claude-session-file-schema/
  and are unverified against any official document.
"""

from __future__ import annotations

import json
import os
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .errors import UserError
from .models import Conversation, Turn

MAX_TITLE = 200
MAX_JSON_BYTES = 1024**3  # refuse a single conversations file bigger than 1 GiB
_CONV_NAME = re.compile(r"^conversations(?:-\d+)?\.json$", re.I)

_HUMAN = {"human", "user"}
_ASSISTANT = {"assistant", "claude"}


def parse_ts(value: Any) -> datetime | None:
    """Tolerant ISO 8601 parser that also works on Python 3.10 (no 'Z', odd fractions)."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            seconds = value / 1000 if value > 1e11 else value
            return datetime.fromtimestamp(seconds, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    if not isinstance(value, str) or not value.strip():
        return None
    s = value.strip()
    if s.endswith(("Z", "z")):
        s = s[:-1] + "+00:00"
    s = re.sub(r"\.(\d+)", lambda m: "." + (m.group(1) + "000000")[:6], s, count=1)
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _clean_turns(turns: list[Turn], last_reply: bool = False) -> list[Turn]:
    """Drop empty turns and merge consecutive assistant turns into one reply. Consecutive user messages are never
    merged: each keeps its own text, time and place. With `last_reply` only the last of consecutive assistant turns is
    kept: in Claude Code the earlier ones are "Let me check ..." notes written between tool calls, not the draft the
    user then corrects."""
    out: list[Turn] = []
    for t in turns:
        text = t.text.strip()
        if not text:
            continue
        if out and out[-1].role == t.role == "assistant" and last_reply:
            out[-1] = Turn(t.role, text, t.ts, t.uid)
        elif out and out[-1].role == t.role == "assistant":
            out[-1].text += "\n\n" + text
        else:
            out.append(Turn(t.role, text, t.ts, t.uid))
    return out


FALLBACK_TITLE = 60


def _title_parts(title: Any, turns: list[Turn], fallback: str) -> tuple[str, int]:
    """The whole title and the length it may be cut to once redacted: a name the chat has (200), else the start of the
    first thing the user wrote (60), else `fallback`. Redaction comes before the cut, never after."""
    if isinstance(title, str) and title.strip():
        return " ".join(title.split()), MAX_TITLE
    for t in turns:
        if t.role == "human":
            return " ".join(t.text.split()), FALLBACK_TITLE
    return fallback, 0


def _title(title: Any, turns: list[Turn], fallback: str) -> str:
    """The title cut the plain way, used to match scope keywords (display titles are cut after redaction)."""
    full, limit = _title_parts(title, turns, fallback)
    return full if not limit or len(full) <= limit else full[:limit].rstrip() + "..."


# ---------------------------------------------------------------- claude.ai export


def _message_text(msg: dict[str, Any]) -> str:
    blocks = msg.get("content")
    parts: list[str] = []
    if isinstance(blocks, list):
        for b in blocks:
            if isinstance(b, str):
                parts.append(b)
            elif isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str):
                parts.append(b["text"])
    elif isinstance(blocks, str):
        parts.append(blocks)
    joined = "\n\n".join(p for p in parts if p.strip())
    if joined:
        return joined
    text = msg.get("text")
    return text if isinstance(text, str) else ""


def parse_claude_ai_data(data: Any, origin: str = "") -> tuple[list[Conversation], list[str]]:
    """Parse the decoded JSON of one conversations file. Returns (conversations, warnings)."""
    warnings: list[str] = []
    if isinstance(data, dict):
        if isinstance(data.get("conversations"), list):
            data = data["conversations"]
        elif "chat_messages" in data or "messages" in data:
            data = [data]
        else:
            raise UserError(f"{origin or 'export'}: expected a list of conversations, found an object")
    if not isinstance(data, list):
        raise UserError(f"{origin or 'export'}: expected a list of conversations")
    convs: list[Conversation] = []
    for i, c in enumerate(data):
        if not isinstance(c, dict):
            warnings.append(f"{origin}: conversation #{i} is not an object, skipped")
            continue
        msgs = c.get("chat_messages", c.get("messages"))
        if not isinstance(msgs, list):
            warnings.append(f"{origin}: conversation #{i} has no chat_messages list, skipped")
            continue
        turns: list[Turn] = []
        for m in msgs:
            if not isinstance(m, dict):
                continue
            who = m.get("sender", m.get("role"))
            who = who.lower() if isinstance(who, str) else ""
            if who in _HUMAN:
                role = "human"
            elif who in _ASSISTANT:
                role = "assistant"
            else:
                continue
            # attachments (pasted file contents) are deliberately ignored: they are not the user's wording
            uid = m.get("uuid")
            turns.append(
                Turn(role, _message_text(m), parse_ts(m.get("created_at")), uid if isinstance(uid, str) else "")
            )
        turns = _clean_turns(turns)
        if not turns:
            continue
        cid = c.get("uuid") if isinstance(c.get("uuid"), str) and c.get("uuid") else f"{origin}#{i}"
        convs.append(
            Conversation(
                id=cid,
                title=_title(c.get("name"), turns, f"conversation {i + 1}"),
                created=parse_ts(c.get("created_at")) or turns[0].ts,
                turns=turns,
                source="claude.ai",
                origin=origin,
                title_full=_title_parts(c.get("name"), turns, f"conversation {i + 1}")[0],
                title_limit=_title_parts(c.get("name"), turns, f"conversation {i + 1}")[1],
            )
        )
    return convs, warnings


def _loads(raw: bytes, origin: str) -> Any:
    try:
        return json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise UserError(f"{origin}: not valid JSON ({e})") from e


def load_claude_ai(path: Path) -> tuple[list[Conversation], list[str]]:
    """Load a claude.ai export from a .zip, an extracted folder, or a conversations.json file."""
    raws: list[tuple[str, bytes]] = []
    if path.is_file() and path.suffix.lower() == ".zip" and not zipfile.is_zipfile(path):
        raise UserError(f"{path}: not a valid zip file (is the download complete?)")
    if path.is_dir():
        files = sorted(p for p in path.rglob("*.json") if _CONV_NAME.match(p.name))
        for p in files:
            if p.stat().st_size > MAX_JSON_BYTES:
                raise UserError(f"{p}: larger than 1 GiB, refusing to load")
            raws.append((str(p), p.read_bytes()))
    elif zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as zf:
            for info in sorted(zf.infolist(), key=lambda i: i.filename):
                if info.is_dir() or not _CONV_NAME.match(os.path.basename(info.filename)):
                    continue
                if info.file_size > MAX_JSON_BYTES:
                    raise UserError(f"{path}:{info.filename}: larger than 1 GiB, refusing to load")
                raws.append((f"{path}:{info.filename}", zf.read(info)))  # read in memory, never extracted
    elif path.is_file():
        if path.stat().st_size > MAX_JSON_BYTES:
            raise UserError(f"{path}: larger than 1 GiB, refusing to load")
        raws.append((str(path), path.read_bytes()))
    if not raws:
        raise UserError(f"{path}: no conversations.json found (expected a claude.ai export zip or folder)")
    convs: list[Conversation] = []
    warnings: list[str] = []
    for origin, raw in raws:
        # every copy of a chat is passed on: `harvest` merges copies by message id, so a later snapshot of a chat adds
        # its new messages instead of being dropped
        cs, ws = parse_claude_ai_data(_loads(raw, origin), origin)
        warnings += ws
        convs += cs
    if zipfile.is_zipfile(path) and path.is_file():
        with zipfile.ZipFile(path) as zf:
            other = sorted(
                i.filename
                for i in zf.infolist()
                if not i.is_dir() and i.filename.lower().endswith((".jsonl", ".md", ".txt"))
            )
        if other:
            warnings.append(
                f"{path}: {len(other)} transcript or session file(s) inside the zip were not read ({other[0]})"
            )
    return convs, warnings


# ---------------------------------------------------------------- Claude Code JSONL

_SYSTEM_REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
# Wrapper blocks that Claude Code writes around a slash command, a local command or a hook. They are not the user's
# words, so they are dropped; the arguments typed after a slash command are the user's words and are kept.
_WRAPPERS = (
    "<command-name>",
    "<command-message>",
    "<command-args>",
    "<local-command",
    "<bash-input>",
    "<bash-stdout>",
    "<bash-stderr>",
    "<user-prompt-submit-hook>",
)
_COMMAND_ARGS = re.compile(r"<command-args>(.*?)</command-args>", re.S)


def _user_words(text: str) -> str:
    """The user's words in a Claude Code user message: all of it, unless it is a wrapper block, in which case only the
    arguments typed after a slash command (empty for the other wrappers)."""
    if not text.startswith(_WRAPPERS):
        return text
    return " ".join(m.strip() for m in _COMMAND_ARGS.findall(text) if m.strip())


def _blocks_text(content: Any) -> tuple[str, bool]:
    """Return (text from text blocks, whether any tool_result block was present)."""
    if isinstance(content, str):
        return content, False
    parts: list[str] = []
    tool_result = False
    if isinstance(content, list):
        for b in content:
            if isinstance(b, dict):
                if b.get("type") == "text" and isinstance(b.get("text"), str):
                    parts.append(b["text"])
                elif b.get("type") == "tool_result":
                    tool_result = True
            elif isinstance(b, str):
                parts.append(b)
    return "\n\n".join(parts), tool_result


def parse_claude_code_lines(lines: list[str], origin: str) -> tuple[Conversation | None, int]:
    """Parse the lines of one session file. Returns (conversation or None, malformed line count)."""
    turns: list[Turn] = []
    bad = 0
    summary = ""
    cwd = ""
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            bad += 1
            continue
        if not isinstance(ev, dict):
            bad += 1
            continue
        typ = ev.get("type")
        if typ == "summary" and isinstance(ev.get("summary"), str):
            summary = summary or ev["summary"]
            continue
        if typ not in ("user", "assistant"):
            continue
        if ev.get("isMeta") or ev.get("isSidechain") or ev.get("isCompactSummary"):
            continue
        if ev.get("isVisibleInTranscriptOnly"):
            continue
        if isinstance(ev.get("cwd"), str):
            cwd = cwd or ev["cwd"]
        msg = ev.get("message")
        if not isinstance(msg, dict):
            continue
        if msg.get("model") == "<synthetic>":
            continue
        text, has_tool_result = _blocks_text(msg.get("content"))
        text = _SYSTEM_REMINDER.sub("", text).strip()
        if typ == "user":
            if has_tool_result and not text:
                continue
            text = _user_words(text)
            if not text:
                continue
            role = "human"
        else:
            if not text:
                continue
            role = "assistant"
        uid = ev.get("uuid")
        turns.append(Turn(role, text, parse_ts(ev.get("timestamp")), uid if isinstance(uid, str) else ""))
    turns = _clean_turns(turns, last_reply=True)
    if not turns:
        return None, bad
    stem = Path(origin).stem
    title = _title(summary, turns, stem)
    full, limit = _title_parts(summary, turns, stem)
    suffix = ""
    folder = Path(cwd.replace("\\", "/")).name if cwd else ""
    if len(folder) >= 4 and folder.lower() not in title.lower():
        suffix = f" [{folder[:1].upper() + folder[1:]}]"  # the project folder names the work, like a title would
        title += suffix
    return (
        Conversation(
            id=str(Path(origin).resolve()),  # one file, one conversation, whatever sessionId its events carry
            title=title,
            created=next((t.ts for t in turns if t.ts), None),
            turns=turns,
            source="claude-code",
            origin=origin,
            title_full=full,
            title_limit=limit,
            title_suffix=suffix,
        ),
        bad,
    )


def default_claude_code_dir() -> Path:
    # CLAUDE_CONFIG_DIR is documented by Claude Code as the config directory override;
    # not exercised against a real install here.
    base = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(base) if base else Path.home() / ".claude") / "projects"


def load_claude_code(path: Path) -> tuple[list[Conversation], list[str]]:
    """Load sessions from a projects directory (<dir>/<project>/*.jsonl) or a single .jsonl file."""
    if path.is_file():
        files = [path]
    elif path.is_dir():
        files = sorted([*path.glob("*/*.jsonl"), *path.glob("*.jsonl")])
        if not files and (path / "projects").is_dir():  # the user pointed at ~/.claude itself
            path = path / "projects"
            files = sorted([*path.glob("*/*.jsonl"), *path.glob("*.jsonl")])
        if not files:
            raise UserError(
                f"no Claude Code sessions found under {path} (expected {path}/<project>/*.jsonl; "
                "the default is ~/.claude/projects)"
            )
    else:
        raise UserError(f"Claude Code directory not found: {path}")
    convs: list[Conversation] = []
    warnings: list[str] = []
    for f in files:
        try:
            lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError as e:
            warnings.append(f"{f}: cannot read ({e}), skipped")
            continue
        conv, bad = parse_claude_code_lines(lines, str(f))
        if bad:
            warnings.append(f"{f}: skipped {bad} malformed line(s)")
        if conv:
            convs.append(conv)
    return convs, warnings


# ---------------------------------------------------------------- plain transcripts

_MARKER = re.compile(r"^[#>*_\s]*(user|human|assistant|claude)(?:\s*(?:\*\*|__))?\s*:\s*(?:\*\*|__)?\s*(.*)$", re.I)
_MARKER_HEADING = re.compile(r"^\s*#{1,6}\s*(user|human|assistant|claude)\s*$", re.I)


def parse_transcript_text(text: str, origin: str) -> Conversation | None:
    turns: list[Turn] = []
    role: str | None = None
    buf: list[str] = []

    def flush() -> None:
        if role is not None:
            turns.append(Turn(role, "\n".join(buf)))

    for line in text.splitlines():
        m = _MARKER.match(line)
        h = _MARKER_HEADING.match(line)
        if m or h:
            flush()
            who = (m or h).group(1).lower()  # type: ignore[union-attr]
            role = "human" if who in _HUMAN else "assistant"
            buf = [m.group(2)] if m else []
        elif role is not None:
            buf.append(line)
    flush()
    turns = _clean_turns(turns)
    if not turns:
        return None
    stem = Path(origin).stem
    full, limit = _title_parts(None, turns, stem)
    return Conversation(
        str(Path(origin).resolve()), _title(None, turns, stem), None, turns, "transcript", origin, full, limit
    )


def _load_transcripts(path: Path) -> tuple[list[Conversation], list[str], list[str]]:
    files = [path] if path.is_file() else sorted([*path.rglob("*.md"), *path.rglob("*.txt")], key=str)
    convs: list[Conversation] = []
    warnings: list[str] = []
    unread: list[str] = []
    for f in files:
        try:
            conv = parse_transcript_text(f.read_text(encoding="utf-8", errors="replace"), str(f))
        except OSError as e:
            warnings.append(f"{f}: cannot read ({e}), skipped")
            continue
        if conv:
            convs.append(conv)
        else:
            unread.append(str(f))
    return convs, warnings, unread


def load_transcripts(path: Path) -> tuple[list[Conversation], list[str]]:
    convs, warnings, _ = _load_transcripts(path)
    return convs, warnings


# ---------------------------------------------------------------- dispatch


def load_source(path: Path) -> tuple[list[Conversation], list[str]]:
    """Work out what `path` is and load it. A folder is read for everything it holds: claude.ai export files, Claude Code
    sessions and transcripts, side by side."""
    if not path.exists():
        raise UserError(f"not found: {path}")
    if path.is_dir():
        convs: list[Conversation] = []
        warnings: list[str] = []
        if any(_CONV_NAME.match(p.name) for p in path.rglob("*.json")):
            c, w = load_claude_ai(path)
            convs += c
            warnings += w
        if any(path.rglob("*.jsonl")):
            c, w = load_claude_code(path)
            convs += c
            warnings += w
        c, w, unread = _load_transcripts(path)
        convs += c
        warnings += w
        if unread and convs:
            warnings.append(
                f"{path}: {len(unread)} .md/.txt file(s) have no 'User:'/'Assistant:' turns and were not read "
                f"(first: {unread[0]})"
            )
        if not convs:
            raise UserError(
                f"{path}: nothing recognisable (looked for conversations.json, *.jsonl, and "
                "*.md/*.txt transcripts with 'User:'/'Assistant:' markers)"
            )
        return convs, warnings
    suffix = path.suffix.lower()
    if suffix == ".zip" or zipfile.is_zipfile(path):
        return load_claude_ai(path)
    if suffix == ".json":
        return load_claude_ai(path)
    if suffix == ".jsonl":
        return load_claude_code(path)
    convs, warnings = load_transcripts(path)
    if not convs:
        raise UserError(f"{path}: no 'User:'/'Assistant:' turns found")
    return convs, warnings
