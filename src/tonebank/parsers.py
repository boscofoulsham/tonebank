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
  can be given. A chat that appears in more than one file (it has the same uuid) is listed once: every copy is read and
  a message with the same id is one occurrence.
- Claude Code session JSONL (~/.claude/projects/<project>/<session>.jsonl): Anthropic does not publish
  a schema for it. Field names (type, message.role, message.content, isMeta, isSidechain,
  isCompactSummary, timestamp, sessionId) follow community write-ups, e.g.
  https://lin-guanguo.github.io/llm-memory-research/agent-cli/claude-session-file-schema/
  and are unverified against any official document.
"""

from __future__ import annotations

import codecs
import hashlib
import io
import json
import os
import re
import stat
import struct
import zipfile
import zlib
from collections import Counter
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .errors import UserError
from .models import Conversation, Turn, whole_characters

MAX_TITLE = 200
MAX_JSON_BYTES = 1024**3  # refuse a single conversations file bigger than 1 GiB
# conversations.json, conversations (1).json, conversations-june.json
_CONV_NAME = re.compile(r"^conversations.*\.json$", re.I)
_TEXT_EXT = (".md", ".txt", ".markdown")
MAX_ZIP_DEPTH = 3  # zips inside zips are opened this many levels down
MAX_NAMES = 4  # file names listed in one warning

_HUMAN = {"human", "user"}
_ASSISTANT = {"assistant", "claude"}
_OTHER_SENDERS = {"system", "tool", "function"}


def colon_offset(s: str) -> str:
    """ "2026-04-01T02:00:00+0530" and "...+05" (no colon) are ISO 8601 too, but Python 3.10 only reads "+05:30"."""
    if ":" in s:
        s = re.sub(r"(?<=\d)([+-]\d{2})(\d{2})$", r"\1:\2", s)
        s = re.sub(r"(?<=\d)([+-]\d{2})$", r"\1:00", s)
    return s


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
    s = colon_offset(s)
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
        return " ".join(whole_characters(title).split()), MAX_TITLE
    for t in turns:
        if t.role == "human":
            return " ".join(t.text.split()), FALLBACK_TITLE
    return fallback, 0


def _title(title: Any, turns: list[Turn], fallback: str) -> str:
    """The title cut the plain way, used to match scope keywords (display titles are cut after redaction)."""
    full, limit = _title_parts(title, turns, fallback)
    return full if not limit or len(full) <= limit else full[:limit].rstrip() + "..."


# ---------------------------------------------------------------- claude.ai export


# blocks of a claude.ai message or a Claude Code user line that are known not to be typed text
_KNOWN_BLOCKS = {
    "text", "image", "document", "file", "tool_use", "tool_result", "server_tool_use", "web_search_tool_result",
    "thinking", "redacted_thinking", "token_budget", "flag",
}  # fmt: skip
_TEXT_KEYS = {"prompt", "text", "content", "message", "input", "body", "words", "query", "transcript"}
_META_KEYS = {
    "type", "subtype", "uuid", "parentUuid", "logicalParentUuid", "sessionId", "timestamp", "created_at", "updated_at",
    "cwd", "version", "gitBranch", "slug", "requestId", "id", "path", "filename",
}  # fmt: skip


def _holds_text(value: Any, key: str = "") -> bool:
    """Whether a record of an unknown kind could hold words somebody typed: a string with a letter in a field such as
    `prompt` or `text`, or a string of two words or more in any field that is not plain bookkeeping."""
    if isinstance(value, str):
        return any(c.isalpha() for c in value) and (key in _TEXT_KEYS or len(value.split()) > 1)
    if isinstance(value, dict):
        return any(_holds_text(v, k) for k, v in value.items() if k not in _META_KEYS)
    if isinstance(value, list):
        return any(_holds_text(v, key) for v in value)
    return False


def _unknown_blocks(content: Any) -> list[str]:
    """The kinds of the blocks in a message of yours that tonebank does not know and that could hold text."""
    if not isinstance(content, list):
        return []
    blocks = [b for b in content if isinstance(b, dict) and b.get("type") not in _KNOWN_BLOCKS]
    return [f"message block {_kind(b)}" for b in blocks if _holds_text(b)]


def _kind(record: dict[str, Any]) -> str:
    kind = record.get("type")
    return f"`{kind[:40]}`" if isinstance(kind, str) and kind else "without a type"


def _unknown_warning(origin: str, kinds: list[str]) -> list[str]:
    if not kinds:
        return []
    counts = sorted(Counter(kinds).items())
    named = ", ".join(f"{k} ({n})" for k, n in counts[:MAX_NAMES])
    more = f" and {len(counts) - MAX_NAMES} more kinds" if len(counts) > MAX_NAMES else ""
    return [
        f"{origin}: {len(kinds)} record(s) of a kind tonebank does not know, which may hold words of yours, were not "
        f"read: {named}{more}"
    ]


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
    attached = 0
    unknown: list[str] = []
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
                if who not in _OTHER_SENDERS and _holds_text(m):
                    unknown.append(f"message from `{who[:40]}`" if who else "message without a sender")
                continue
            if role == "human":
                unknown += _unknown_blocks(m.get("content"))
            # attachments (pasted file contents) are not the user's wording and are not read; they are counted below
            if role == "human" and (m.get("attachments") or m.get("files")):
                attached += 1
            uid = m.get("uuid")
            turns.append(
                Turn(role, _message_text(m), parse_ts(m.get("created_at")), uid if isinstance(uid, str) else "")
            )
        turns = _clean_turns(turns)
        if not turns:
            continue
        created = parse_ts(c.get("created_at")) or turns[0].ts
        title_full, title_limit = _title_parts(c.get("name"), turns, f"conversation {i + 1}")
        if isinstance(c.get("uuid"), str) and c.get("uuid"):
            cid = c["uuid"]
        elif created is not None:
            # no uuid: the same chat in two files is told by its title, start time and first message
            key = f"{title_full}|{created.isoformat()}|{turns[0].role}|{turns[0].text}"
            cid = "chat-" + hashlib.sha1(key.encode()).hexdigest()[:16]
        else:
            cid = f"{origin}#{i}"
        convs.append(
            Conversation(
                id=cid,
                title=_title(c.get("name"), turns, f"conversation {i + 1}"),
                created=created,
                turns=turns,
                source="claude.ai",
                origin=origin,
                title_full=title_full,
                title_limit=title_limit,
            )
        )
    if attached:
        warnings.append(
            f"{origin}: {attached} of your message(s) carry attachments (pasted or uploaded files); the text of "
            "attachments is not read, only what you typed"
        )
    return convs, warnings + _unknown_warning(origin, unknown)


def _cp1252_bytes(e: UnicodeError) -> tuple[str, int]:
    """Decoding error handler: each byte that is not UTF-8 is read as Windows-1252 (Latin-1 for the five bytes that
    Windows-1252 leaves undefined), and decoding goes on after it."""
    if not isinstance(e, UnicodeDecodeError):  # pragma: no cover - only used for decoding
        raise e
    bad = e.object[e.start : e.end]
    return "".join(_one_byte(b) for b in bad), e.end


def _one_byte(b: int) -> str:
    raw = bytes([b])
    try:
        return raw.decode("cp1252")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


codecs.register_error("tonebank-cp1252", _cp1252_bytes)
# characters of more than one byte in UTF-8, and those of them that Windows-1252 text hardly ever forms by accident:
# accented Latin letters and signs (C2 to C5) and everything of three or four bytes
_MULTI = re.compile(rb"[\xc2-\xdf][\x80-\xbf]|[\xe0-\xef][\x80-\xbf]{2}|[\xf0-\xf4][\x80-\xbf]{3}")
_CLEAR = re.compile(rb"[\xc2-\xc5][\x80-\xbf]|[\xe0-\xef][\x80-\xbf]{2}|[\xf0-\xf4][\x80-\xbf]{3}")
_HIGH = re.compile(rb"[\x80-\xff]")


def decode_text(raw: bytes, origin: str) -> tuple[str, list[str]]:
    """Text from bytes, never losing a character silently: UTF-8 (a byte-order mark is dropped), UTF-16, and UTF-8 with
    some bytes that are not (each of those alone is read as Windows-1252, so the rest keeps its accents and a listed
    name in it is still found). A file with no sign of UTF-8 is read as Windows-1252 whole, else as Latin-1. Returns
    the text and a warning when it was not clean UTF-8."""
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        try:
            return raw.decode("utf-16"), []
        except UnicodeDecodeError:
            pass
    if raw[:4096].count(0) * 4 >= len(raw[:4096]) and len(raw) >= 4:  # UTF-16 with no mark: every other byte is 0
        sample = raw[:4096]
        codec = "utf-16-le" if sample[1::2].count(0) > sample[0::2].count(0) else "utf-16-be"
        try:
            return raw.decode(codec), [f"{origin}: UTF-16 text without a byte-order mark; read as {codec}"]
        except UnicodeDecodeError:
            pass
    try:
        return raw.decode("utf-8-sig"), []
    except UnicodeDecodeError:
        pass
    good = _MULTI.findall(raw)
    stray = len(_HIGH.findall(raw)) - sum(map(len, good))
    if raw.startswith(codecs.BOM_UTF8) or _CLEAR.search(raw) or len(good) > 3 * stray:
        return raw.decode("utf-8-sig", "tonebank-cp1252"), [
            f"{origin}: UTF-8 text with {stray} byte(s) that are not UTF-8; those were read as Windows-1252, check them"
        ]
    try:
        return raw.decode("cp1252"), [f"{origin}: not UTF-8 text; read as Windows-1252, check the accents and quotes"]
    except UnicodeDecodeError:
        return raw.decode("latin-1"), [f"{origin}: not UTF-8 text; read as Latin-1, check the accents and quotes"]


def _loads(raw: bytes, origin: str) -> tuple[Any, list[str]]:
    text, warnings = decode_text(raw, origin)
    try:
        return json.loads(text), warnings
    except json.JSONDecodeError as e:
        raise UserError(f"{origin}: not valid JSON ({e})") from e


def _hidden(name: str) -> bool:
    return (name.startswith(".") and name not in (".", "..")) or name == "__MACOSX"


def _walk(path: Path, warnings: list[str] | None = None) -> list[Path]:
    """Every file below `path`, in path order. Hidden files and folders (a name that starts with a dot) and __MACOSX are
    left out without a word: they are system files. A link to a folder is followed; a folder that was already read (a
    link that points back up the tree, or two links to one folder) is not read twice and is named in `warnings`, and so
    is a folder that cannot be listed and anything that is not a regular file (opening a named pipe would wait for
    ever)."""
    out: list[Path] = []
    seen: dict[tuple[int, int], str] = {}

    def onerror(e: OSError) -> None:
        if warnings is not None:
            where = e.filename if e.filename is not None else path
            warnings.append(f"{where}: cannot list this folder ({e.strerror or e}); the files in it were not read")

    for dp, dirs, files in os.walk(path, followlinks=True, onerror=onerror):
        try:
            st = os.stat(dp)
            key = (st.st_dev, st.st_ino)
        except OSError:
            key = None
        if key is not None and key[1] != 0:
            if key in seen:
                if warnings is not None:
                    warnings.append(f"{dp}: the same folder as {seen[key]}, which is read already; not read again")
                dirs[:] = []
                continue
            seen[key] = dp
        for d in sorted(d for d in dirs if _hidden(d) and d != "__MACOSX"):
            if warnings is not None:
                warnings.append(f"{Path(dp) / d}: hidden folder, not read (give it as a source to read it)")
        dirs[:] = sorted(d for d in dirs if not _hidden(d))
        for f in (Path(dp) / f for f in sorted(files) if not _hidden(f)):
            if _special(f):
                if warnings is not None:
                    warnings.append(f"{f}: not a regular file (a pipe, socket or device), not read")
            else:
                out.append(f)
    return out


def _special(f: Path) -> bool:
    """A named pipe, socket or device. A broken link is not one: reading it fails with its own message."""
    try:
        mode = f.stat().st_mode
    except OSError:
        return False
    return not (stat.S_ISREG(mode) or stat.S_ISDIR(mode))


def _subagent(parts: tuple[str, ...]) -> bool:
    return "subagents" in parts  # logs of agents Claude Code started: their prompts were written by an agent, not you


def _names(names: list[str]) -> str:
    shown = ", ".join(names[:MAX_NAMES])
    return shown + (f" and {len(names) - MAX_NAMES} more" if len(names) > MAX_NAMES else "")


def json_lines(text: str) -> list[str]:
    """The records of a .jsonl file. Only a line feed or a carriage return ends one: U+2028, U+2029 and U+0085 stand
    unescaped inside JSON strings (JSON.stringify writes them so), and `str.splitlines` would cut a record there."""
    return re.split(r"[\r\n]+", text)


def _read_session(raw: bytes, origin: str) -> tuple[Conversation | None, list[str]]:
    text, warnings = decode_text(raw, origin)
    unknown: list[str] = []
    conv, bad = parse_claude_code_lines(json_lines(text), origin, unknown)
    if bad:
        warnings.append(f"{origin}: skipped {bad} malformed line(s) (not JSON, so a message in one is not listed)")
    return conv, warnings + _unknown_warning(origin, unknown)


SESSION_PROBE = 50  # lines looked at to tell a session file from another .jsonl file


def looks_like_session(lines: Iterable[bytes]) -> bool:
    """Whether a .jsonl file is a Claude Code session, from its first lines: a user or assistant line with a message, or
    another line of a known kind that names its session."""
    for n, line in enumerate(lines):
        if n >= SESSION_PROBE:
            break
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        kind = ev.get("type")
        if kind in ("user", "assistant") and isinstance(ev.get("message"), dict):
            return True
        if isinstance(kind, str) and (kind in _HANDLED or kind in _KNOWN_LINES) and "sessionId" in ev:
            return True
    return False


def _read_transcript(raw: bytes, origin: str) -> tuple[Conversation | None, list[str]]:
    text, warnings = decode_text(raw, origin)
    return parse_transcript_text(text, origin), warnings


_ZIP_ERRORS = (
    zipfile.BadZipFile,
    RuntimeError,
    NotImplementedError,
    zlib.error,
    EOFError,
    OSError,
    ValueError,
    struct.error,
)


def _member_error(e: Exception) -> str:
    if isinstance(e, RuntimeError) and "encrypted" in str(e).lower():
        return "password-protected"
    return f"{type(e).__name__}: {e}" if str(e) else type(e).__name__


def _zread(zf: zipfile.ZipFile, info: zipfile.ZipInfo, name: str, warnings: list[str]) -> bytes | None:
    """The bytes of one zip member, or None with a warning when it cannot be read (corrupt, password-protected, an
    unsupported compression): the rest of the zip is still read."""
    try:
        return zf.read(info)
    except _ZIP_ERRORS as e:
        warnings.append(f"{name}: cannot be read from the zip ({_member_error(e)}), not read")
        return None


def _read_zip(
    zf: zipfile.ZipFile, origin: str, depth: int, convs: list[Conversation], warnings: list[str], unread: list[str]
) -> int:
    """Everything in a zip that is in a format tonebank reads: conversations*.json, Claude Code sessions (.jsonl),
    transcripts (.md, .txt, .markdown) and zips inside it (down to MAX_ZIP_DEPTH). Read in memory, never extracted.
    The logs and tool output of a zipped Claude Code folder are named and not read, as in a folder on disk.
    Returns how many conversations*.json files it found."""
    found = 0
    hidden_seen: set[str] = set()
    agents: list[str] = []
    side: list[str] = []
    members = {tuple(i.filename.replace("\\", "/").split("/")): i for i in zf.infolist() if not i.is_dir()}

    def is_session(f: tuple[str, ...]) -> bool:
        try:
            with zf.open(members[f]) as fh:
                return looks_like_session(fh)
        except _ZIP_ERRORS:
            return True  # it cannot be read: what lies beside it is not taken for something you typed

    storage = _Storage(members, is_session)
    for info in sorted(zf.infolist(), key=lambda i: i.filename):
        parts = info.filename.replace("\\", "/").split("/")
        if info.is_dir() or "__MACOSX" in parts or _hidden(parts[-1]):
            continue
        hid = next((i for i, p in enumerate(parts[:-1]) if _hidden(p)), None)
        if hid is not None:
            top = "/".join(parts[: hid + 1])
            if top not in hidden_seen:
                hidden_seen.add(top)
                warnings.append(f"{origin}:{top}: hidden folder inside the zip, not read")
            continue
        base, low, name = parts[-1], parts[-1].lower(), f"{origin}:{info.filename}"
        if low.endswith(".jsonl") and _subagent(tuple(parts)):
            agents.append(info.filename)
            continue
        if storage.holds(tuple(parts)):
            side.append(info.filename)
            continue
        if _CONV_NAME.match(base):
            found += 1
            if info.file_size > MAX_JSON_BYTES:
                warnings.append(f"{name}: larger than 1 GiB, not read")
                continue
            raw = _zread(zf, info, name, warnings)
            if raw is None:
                continue
            try:
                data, w = _loads(raw, name)
                warnings += w
                cs, w = parse_claude_ai_data(data, name)
            except UserError as e:  # a broken member does not stop the rest of the zip
                warnings.append(f"{e}, not read")
                continue
            convs += cs
            warnings += w
        elif low.endswith(".zip") and depth < MAX_ZIP_DEPTH and info.file_size <= MAX_JSON_BYTES:
            raw = _zread(zf, info, name, warnings)
            if raw is None:
                continue
            try:
                inner = zipfile.ZipFile(io.BytesIO(raw))
            except _ZIP_ERRORS:
                unread.append(info.filename)
                continue
            with inner:
                found += _read_zip(inner, name, depth + 1, convs, warnings, unread)
        elif low.endswith(".jsonl") or low.endswith(_TEXT_EXT):
            raw = _zread(zf, info, name, warnings)
            if raw is None:
                continue
            reader = _read_session if low.endswith(".jsonl") else _read_transcript
            conv, w = reader(raw, name)
            warnings += w
            if conv:
                convs.append(conv)
            else:
                unread.append(info.filename)
        else:
            unread.append(info.filename)
    for names, reason in ((agents, AGENT_REASON), (side, SIDE_REASON)):
        if names:
            warnings.append(f"{origin}: {len(names)} file(s) inside the zip {reason}, not read ({_names(names)})")
    return found


AGENT_REASON = "are logs of agents that Claude Code started (written by an agent, not you)"
SIDE_REASON = "are beside Claude Code sessions but are not session files (tool output and notes, not typed by you)"


class _Storage:
    """Which files, given as path parts, are Claude Code's own storage and not a session `.jsonl`: tool output and
    notes, never read as transcripts. They are the files
    - under a folder called `tool-results`;
    - in a folder named after a session beside it (`<project>/<session>/` next to `<session>.jsonl`);
    - below a `projects` folder that is `.claude/projects` or holds sessions (`projects/<project>/<session>.jsonl`), or
      below a project folder with sessions as Claude Code names it (`-home-dev-site`). An export (conversations*.json,
      .zip) that lies there is still read. Any other folder called `projects` is an ordinary folder.
    `is_session` tells whether a `.jsonl` file holds a session: test data in a `.jsonl` file is not one."""

    def __init__(self, files: Iterable[tuple[str, ...]], is_session: Callable[[tuple[str, ...]], bool]) -> None:
        sessions = [f for f in files if f[-1].lower().endswith(".jsonl") and not _subagent(f) and is_session(f)]
        self._session_dirs = {(*f[:-1], f[-1][: -len(".jsonl")]) for f in sessions}
        self._roots = {f[:-2] for f in sessions if len(f) > 2 and f[-3] == "projects"}
        self._roots |= {f[:-1] for f in sessions if len(f) > 1 and f[-2].startswith("-")}

    def holds(self, f: tuple[str, ...]) -> bool:
        low = f[-1].lower()
        if low.endswith(".jsonl"):
            return False
        above = [f[:n] for n in range(1, len(f))]
        if "tool-results" in f[:-1] or any(d in self._session_dirs for d in above):
            return True
        if _CONV_NAME.match(low) or low.endswith(".zip"):
            return False
        return any(d in self._roots or d[-2:] == (".claude", "projects") for d in above)


PROJECTS_NOTE = "project instructions (`prompt_template` in projects.json) are not read"


def _zip_warnings(origin: str, unread: list[str]) -> list[str]:
    out = []
    if any(n.lower().rsplit("/", 1)[-1] == "projects.json" for n in unread):
        out.append(f"{origin}: {PROJECTS_NOTE}")
        unread = [n for n in unread if n.lower().rsplit("/", 1)[-1] != "projects.json"]
    if unread:
        out.append(f"{origin}: {len(unread)} file(s) inside the zip were not read ({_names(unread)})")
    return out


def load_zip(path: Path) -> tuple[list[Conversation], list[str]]:
    """Read one zip: claude.ai export, and whatever else in it is in a format tonebank reads."""
    if not zipfile.is_zipfile(path):
        raise UserError(f"{path}: not a valid zip file (is the download complete?)")
    convs: list[Conversation] = []
    warnings: list[str] = []
    unread: list[str] = []
    try:
        zf_ctx = zipfile.ZipFile(path)
    except _ZIP_ERRORS as e:
        raise UserError(f"{path}: cannot open the zip ({_member_error(e)})") from e
    with zf_ctx as zf:
        found = _read_zip(zf, str(path), 0, convs, warnings, unread)
    if not found and not convs and not warnings:
        raise UserError(f"{path}: no conversations.json found (expected a claude.ai export zip or folder)")
    return convs, warnings + _zip_warnings(str(path), unread)


def _load_json_file(path: Path) -> tuple[list[Conversation], list[str]]:
    if path.stat().st_size > MAX_JSON_BYTES:
        raise UserError(f"{path}: larger than 1 GiB, refusing to load")
    data, warnings = _loads(path.read_bytes(), str(path))
    # every copy of a chat is passed on: `harvest` merges copies by message id, so a later snapshot of a chat adds its
    # new messages instead of being dropped
    convs, w = parse_claude_ai_data(data, str(path))
    return convs, warnings + w


def load_claude_ai(path: Path) -> tuple[list[Conversation], list[str]]:
    """Load a claude.ai export from a .zip, an extracted folder (every conversations*.json and zip inside it, at any
    depth), or one conversations file."""
    if path.is_dir():
        convs: list[Conversation] = []
        warnings: list[str] = []
        found = False
        for f in _walk(path, warnings):
            if _CONV_NAME.match(f.name):
                found = True
                c, w = _load_json_file(f)
            elif f.suffix.lower() == ".zip" and zipfile.is_zipfile(f):
                try:
                    c, w = load_zip(f)
                except UserError:
                    continue  # a zip that is not an export
                found = True
            else:
                continue
            convs += c
            warnings += w
        if not found:
            raise UserError(f"{path}: no conversations.json found (expected a claude.ai export zip or folder)")
        return convs, warnings
    if path.is_file() and (path.suffix.lower() == ".zip" or zipfile.is_zipfile(path)):
        return load_zip(path)
    if path.is_file():
        return _load_json_file(path)
    raise UserError(f"{path}: no conversations.json found (expected a claude.ai export zip or folder)")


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
    "<task-notification>",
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


# Kinds of session line and of attachment, as Claude Code 2.1.358 writes them and as public format notes list them.
# None of these holds a typed message that is not also in a `user` line, a `queued_command` attachment or a
# `queue-operation` line. A kind that is in no list here is counted in a warning when it could hold text.
_HANDLED = {"user", "assistant", "summary", "attachment", "queue-operation"}
_KNOWN_LINES = {
    "system", "progress", "permission-mode", "last-prompt", "ai-title", "custom-title", "agent-name", "agent-color",
    "agent-setting", "tag", "task-summary", "pr-link", "mode", "worktree-state", "content-replacement",
    "file-history-snapshot", "attribution-snapshot", "marble-origami-commit", "marble-origami-snapshot",
    "speculation-accept", "api-request-route", "api-request-shape", "api-request-blob", "api-request", "atis-latch",
    "tools-used", "cost-state",
}  # fmt: skip
_KNOWN_ATTACHMENTS = {
    "file", "edited_text_file", "directory", "compact_file_reference", "opened_file_in_ide", "command_permissions",
    "plan_mode", "plan_mode_exit", "auto_mode", "auto_mode_exit", "plan_file_reference", "skill_listing", "dynamic_skill",
    "invoked_skills", "task_reminder", "todo_reminder", "diagnostics", "date_change", "date", "deferred_tools_delta",
    "deferred_tools_record", "mcp_instructions_delta", "agent_listing_delta", "ultrathink_effort", "nested_memory",
    "environment", "model", "total_tokens_reminder", "session_context", "remote_session_change", "prompt_snapshot",
}  # fmt: skip
# `commandMode` of a queued entry that is not a message, and `origin.kind` of a message that a program wrote
_OTHER_MODES = {"bash", "task-notification", "orphaned-permission", "poll-event"}
_NOT_YOU = {
    "task-notification", "coordinator", "auto-continuation", "plugin", "peer", "observer", "observer-activity",
    "slack-ping",
}  # fmt: skip
_QUEUE_BLOCKS = re.compile(r"^<(?:wake|relay|system-reminder|system-note|cross-session-message|agent-message)[\s>]")
_PASTED = re.compile(r"\[(?:Pasted text|Image|\.\.\.Truncated text) #\d+[^\]]*\]")


def _known_attachment(kind: Any) -> bool:
    return isinstance(kind, str) and (kind in _KNOWN_ATTACHMENTS or kind.startswith("hook_"))


def _by_program(record: dict[str, Any]) -> bool:
    origin = record.get("origin")
    return isinstance(origin, dict) and origin.get("kind") in _NOT_YOU


def _squash(text: str) -> str:
    return " ".join(text.split())


_COMMAND = re.compile(r"/[\w:.\-]+(?:\s+(.*))?", re.S)  # "/review keep it short"


def _same_words(turn: Turn, text: str) -> bool:
    return _squash(turn.text) == _squash(text)


class _Queue:
    """The messages typed while Claude Code was working. It logs each as a `queue-operation` line (`enqueue`, with the
    words in `content`), and once the message is taken up it writes them again, as a `queued_command` attachment or a
    `user` line. When the session ended first, or an older version wrote no attachment, the log holds the only copy: it
    is listed then, once, at the place of its first entry."""

    def __init__(self) -> None:
        self.waiting: dict[str, Turn] = {}  # words -> the place holder in the list of turns
        self.seen: set[str] = set()  # words of every message that was taken up, typed or not

    def log(self, ev: dict[str, Any], turns: list[Turn]) -> None:
        text, _ = _blocks_text(ev.get("content"))
        text = _SYSTEM_REMINDER.sub("", text).strip()
        if not text or _QUEUE_BLOCKS.match(text):
            return
        text = _user_words(text)
        command = _COMMAND.fullmatch(text)
        if text and _squash(text) not in self.waiting and not (command and not command.group(1)):
            turn = Turn("human", text, parse_ts(ev.get("timestamp")))
            self.waiting[_squash(text)] = turn
            turns.append(turn)

    def taken_up(self, text: str) -> None:
        self.seen.add(_squash(_SYSTEM_REMINDER.sub("", text)))
        self.seen |= {_squash(m) for m in re.findall(r"<(?:command-args|bash-input)>(.*?)</", text, re.S)}

    def left(self, turns: list[Turn]) -> list[Turn]:
        """`turns` without the place holders of messages that stand there in their own right."""
        drop = {id(t) for words, t in self.waiting.items() if self._stands(words)}
        return [t for t in turns if id(t) not in drop]

    def _stands(self, words: str) -> bool:
        command = _COMMAND.fullmatch(words)  # a `user` line keeps the words after a slash command apart
        return words in self.seen or bool(command and command.group(1) in self.seen) or self._pasted(words)

    def _pasted(self, words: str) -> bool:
        """The log may show a paste as "[Pasted text #1 +20 lines]" where the message has the text itself."""
        parts = _PASTED.split(words)
        if len(parts) == 1:
            return False
        rx = re.compile(r".*".join(re.escape(p) for p in parts), re.S)
        return any(rx.fullmatch(s) for s in self.seen)


def _queued(ev: dict[str, Any], a: dict[str, Any], turns: list[Turn], unknown: list[str], queue: _Queue) -> None:
    """A `queued_command` attachment: a message you typed while Claude Code was working, unless it is marked as a shell
    command, a task notification or another program's message."""
    text, _ = _blocks_text(a.get("prompt"))
    queue.taken_up(text)
    mode = a.get("commandMode")
    if mode in _OTHER_MODES or _by_program(a) or _by_program(ev):
        return
    if mode not in (None, "prompt"):
        if _holds_text(a.get("prompt"), "prompt"):
            unknown.append(f"queued command of mode `{str(mode)[:40]}`")
        return
    unknown += _unknown_blocks(a.get("prompt"))
    text = _SYSTEM_REMINDER.sub("", text).strip()
    text = "" if _QUEUE_BLOCKS.match(text) else _user_words(text)
    if text:
        ts = parse_ts(ev.get("timestamp")) or parse_ts(a.get("timestamp"))
        ids = [i for i in (a.get("source_uuid"), ev.get("uuid")) if isinstance(i, str) and i]
        turns.append(Turn("human", text, ts, ids[0] if ids else ""))


def parse_claude_code_lines(
    lines: list[str], origin: str, unknown: list[str] | None = None
) -> tuple[Conversation | None, int]:
    """Parse the lines of one session file. Returns (conversation or None, malformed line count). The kinds of the lines,
    attachments and blocks that are not known and could hold text are added to `unknown`."""
    turns: list[Turn] = []
    bad = 0
    summary = ""
    cwd = ""
    known = False  # a line of a known kind was seen: this is a session, not some other .jsonl file
    strange: list[str] = []
    queue = _Queue()
    queued: list[Turn] = []  # the messages that came from `queued_command` attachments
    last: Turn | None = None  # the last message of yours, place holders of the queue aside
    for line in lines:
        line = line.strip().lstrip("\ufeff")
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
            summary = summary or whole_characters(ev["summary"])
            continue
        if not isinstance(typ, str) or (typ not in _HANDLED and typ not in _KNOWN_LINES):
            if _holds_text(ev):
                strange.append(f"line {_kind(ev)}")
            continue
        known = True
        if typ == "user" and isinstance(ev.get("message"), dict):
            queue.taken_up(_blocks_text(ev["message"].get("content"))[0])
        if ev.get("isMeta") or ev.get("isSidechain") or ev.get("isCompactSummary"):
            continue
        if ev.get("isVisibleInTranscriptOnly"):
            continue
        if typ == "queue-operation":
            queue.log(ev, turns)
            continue
        if typ == "attachment":
            a = ev.get("attachment")
            kind = a.get("type") if isinstance(a, dict) else None
            if kind == "queued_command":
                before = len(turns)
                _queued(ev, a, turns, strange, queue)
                if any(t.uid and t.uid == turns[-1].uid for t in turns[:before]):
                    del turns[before:]  # a `user` line above has it
                elif len(turns) > before:
                    last = turns[-1]
                    queued.append(last)
            elif not _known_attachment(kind) and _holds_text(a, "content"):
                strange.append(f"attachment {_kind(a if isinstance(a, dict) else {})}")
            continue
        if typ not in ("user", "assistant"):
            continue
        if isinstance(ev.get("cwd"), str):
            cwd = cwd or whole_characters(ev["cwd"])
        msg = ev.get("message")
        if not isinstance(msg, dict):
            if typ == "user" and _holds_text(ev):
                strange.append("line `user` without a message")
            continue
        if msg.get("model") == "<synthetic>":
            continue
        text, has_tool_result = _blocks_text(msg.get("content"))
        if typ == "user":
            strange += _unknown_blocks(msg.get("content"))
            if _by_program(ev):
                continue
        text = _SYSTEM_REMINDER.sub("", text).strip()
        uid = ev.get("uuid")
        uid = uid if isinstance(uid, str) else ""
        if typ == "user":
            if has_tool_result and not text:
                continue
            text = _user_words(text)
            if not text:
                continue
            role = "human"
            # a queued message that a `user` line writes again is one message: the line has its id, or its words and no
            # other message of yours in between
            twin = next((t for t in queued if (uid and t.uid == uid) or (t is last and _same_words(t, text))), None)
            if twin is not None:
                queued.remove(twin)
                turns = [t for t in turns if t is not twin]
        else:
            if not text:
                continue
            role = "assistant"
        turns.append(Turn(role, text, parse_ts(ev.get("timestamp")), uid))
        if role == "human":
            last = turns[-1]
    if unknown is not None and known:
        unknown += strange
    turns = queue.left(turns)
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
    """Load sessions from a projects directory (<dir>/<project>/<session>.jsonl, any depth), from a `.claude` folder (its
    `projects` folder is read whenever it exists) or from a single .jsonl file. A .jsonl file that holds no session
    (such as `history.jsonl`, the prompt history) is named in a warning."""
    warnings: list[str] = []
    if path.is_file():
        files = [path]
    elif path.is_dir():
        root = path / "projects" if (path / "projects").is_dir() else path
        files = [f for f in _walk(root, warnings) if f.suffix.lower() == ".jsonl"]
        if root != path:
            files += [f for f in sorted(path.glob("*.jsonl")) if not f.name.startswith(".") and not _special(f)]
        if not files:
            raise UserError(
                f"no Claude Code sessions found under {path} (expected {path}/<project>/*.jsonl; "
                "the default is ~/.claude/projects)"
            )
    else:
        raise UserError(f"Claude Code directory not found: {path}")
    convs: list[Conversation] = []
    unread: list[Path] = []
    agents = [f for f in files if _subagent((f.relative_to(path) if path.is_dir() else f).parts)]
    files = [f for f in files if f not in agents]
    for f in files:
        try:
            conv, w = _read_session(f.read_bytes(), str(f))
        except OSError as e:
            warnings.append(f"{f}: cannot read ({e}), skipped")
            continue
        warnings += w
        if conv:
            convs.append(conv)
        else:
            unread.append(f)
    warnings += _unread_warnings("hold no Claude Code session (history.jsonl is a prompt history)", unread, path)
    warnings += _unread_warnings(AGENT_REASON, agents, path)
    return convs, warnings


def _unread_warnings(reason: str, files: list[Path], base: Path) -> list[str]:
    """One warning per folder for the files in it that were not read, with a few names and the count."""
    by_dir: dict[Path, list[str]] = {}
    for f in files:
        by_dir.setdefault(f.parent, []).append(f.name)
    out = [f"{d}: {len(n)} file(s) {reason}, not read ({_names(n)})" for d, n in sorted(by_dir.items())]
    if len(out) > 8:
        rest = sum(len(n) for d, n in sorted(by_dir.items())[7:])
        out = out[:7] + [f"{base}: {rest} more file(s) in {len(by_dir) - 7} other folder(s) {reason}, not read"]
    return out


# ---------------------------------------------------------------- plain transcripts

_MARKER = re.compile(r"^[#>*_\s]*(user|human|assistant|claude)(?:\s*(?:\*\*|__))?\s*:\s*(?:\*\*|__)?\s*(.*)$", re.I)
_INVISIBLE_START = "\ufeff\u200b\u200c\u200d\u200e\u200f\u2060\u00ad"
_MARKER_HEADING = re.compile(r"^\s*#{1,6}\s*(user|human|assistant|claude)\s*$", re.I)


def parse_transcript_text(text: str, origin: str) -> Conversation | None:
    turns: list[Turn] = []
    role: str | None = None
    buf: list[str] = []

    def flush() -> None:
        if role is not None:
            turns.append(Turn(role, "\n".join(buf)))

    # only a real line end starts a line: U+2028 and the like stand inside a sentence, so `Claude:` after one is no marker
    for line in re.split(r"\r\n|\n|\r", text):
        # a byte-order mark or other invisible character at the start of a line (two files joined with `cat`) must not
        # hide the turn marker after it
        head = line.lstrip(_INVISIBLE_START)
        m = _MARKER.match(head)
        h = _MARKER_HEADING.match(head)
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


def load_transcripts(path: Path) -> tuple[list[Conversation], list[str]]:
    """A transcript file, or every .md/.txt/.markdown file in a folder (any depth, any case of the extension)."""
    warnings: list[str] = []
    files = [path] if path.is_file() else [f for f in _walk(path, warnings) if f.name.lower().endswith(_TEXT_EXT)]
    convs: list[Conversation] = []
    unread: list[Path] = []
    for f in files:
        try:
            conv, w = _read_transcript(f.read_bytes(), str(f))
        except OSError as e:
            warnings.append(f"{f}: cannot read ({e}), skipped")
            continue
        warnings += w
        if conv:
            convs.append(conv)
        else:
            unread.append(f)
    if path.is_file() and not convs:
        raise UserError(f"{path}: no 'User:'/'Assistant:' turns found")
    warnings += _unread_warnings("have no 'User:'/'Assistant:' turns", unread, path)
    return convs, warnings


# ---------------------------------------------------------------- dispatch


def _load_folder(path: Path) -> tuple[list[Conversation], list[str]]:
    """A folder is read for everything it holds, at any depth: claude.ai export files (conversations*.json), zips,
    Claude Code sessions (.jsonl) and transcripts (.md, .txt, .markdown), side by side. A file in none of those formats
    is named in a warning, one per folder. Hidden files and folders and __MACOSX are not mentioned."""
    convs: list[Conversation] = []
    warnings: list[str] = []
    other: list[Path] = []
    no_session: list[Path] = []
    no_turns: list[Path] = []
    agents: list[Path] = []
    side: list[Path] = []
    files = _walk(path, warnings)

    def is_session(f: tuple[str, ...]) -> bool:
        try:
            with Path(*f).open("rb") as fh:
                return looks_like_session(fh)
        except OSError:
            return True

    storage = _Storage((f.absolute().parts for f in files), is_session)
    for f in files:
        low = f.name.lower()
        try:
            if low.endswith(".jsonl") and _subagent(f.relative_to(path).parts):
                agents.append(f)
                continue
            if storage.holds(f.absolute().parts):
                side.append(f)
                continue
            if _CONV_NAME.match(f.name):
                c, w = _load_json_file(f)
            elif low.endswith(".zip"):
                if not zipfile.is_zipfile(f):
                    warnings.append(f"{f}: not a valid zip file (is the download complete?), not read")
                    continue
                c, w = load_zip(f)
            elif low.endswith(".jsonl"):
                conv, w = _read_session(f.read_bytes(), str(f))
                c = [conv] if conv else []
                if not conv:
                    no_session.append(f)
            elif low.endswith(_TEXT_EXT):
                conv, w = _read_transcript(f.read_bytes(), str(f))
                c = [conv] if conv else []
                if not conv:
                    no_turns.append(f)
            else:
                other.append(f)
                continue
        except UserError as e:
            warnings.append(f"{e}, not read")
            continue
        except OSError as e:
            warnings.append(f"{f}: cannot read ({e}), skipped")
            continue
        convs += c
        warnings += w
    warnings += _unread_warnings("hold no Claude Code session (history.jsonl is a prompt history)", no_session, path)
    warnings += _unread_warnings("have no 'User:'/'Assistant:' turns", no_turns, path)
    warnings += _unread_warnings(AGENT_REASON, agents, path)
    warnings += _unread_warnings(SIDE_REASON, side, path)
    projects = [f for f in other if f.name.lower() == "projects.json"]
    for f in projects:
        warnings.append(f"{f}: {PROJECTS_NOTE}")
    warnings += _unread_warnings(
        "are not an export, session or transcript", [f for f in other if f not in projects], path
    )
    return convs, warnings


def load_source(path: Path) -> tuple[list[Conversation], list[str]]:
    """Work out what `path` is and load it."""
    if not path.exists():
        raise UserError(f"not found: {path}")
    if _special(path):
        raise UserError(f"{path}: not a regular file (a pipe, socket or device)")
    if path.is_dir():
        convs, warnings = _load_folder(path)
        if not convs:
            raise UserError(
                f"{path}: nothing recognisable (looked for conversations*.json, zips, *.jsonl, and "
                "*.md/*.txt/*.markdown transcripts with 'User:'/'Assistant:' markers)"
                + (f"; {warnings[0]}" if warnings else "")
            )
        return convs, warnings
    suffix = path.suffix.lower()
    if suffix == ".zip" or zipfile.is_zipfile(path):
        return load_claude_ai(path)
    if suffix == ".json":
        return load_claude_ai(path)
    if suffix == ".jsonl":
        convs, warnings = load_claude_code(path)
        if not convs:
            raise UserError(f"{path}: no Claude Code session found in it")
        return convs, warnings
    return load_transcripts(path)
