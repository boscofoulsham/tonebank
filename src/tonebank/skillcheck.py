"""Validate SKILL.md files against the Agent Skills rules.

Rules (checked 3 Dec 2026) from the open specification, https://agentskills.io/specification :
- `name`: required, 1-64 chars, lowercase letters/digits/hyphens, no leading/trailing/double hyphen,
  must equal the parent directory name.
- `description`: required, 1-1024 chars, says what the skill does and when to use it.
- optional fields: license, compatibility (<= 500 chars), metadata, allowed-tools.
Claude Code's own page, https://code.claude.com/docs/en/skills , says the frontmatter must open on the
very first line of the file and that unknown fields are ignored.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def parse_frontmatter(text: str) -> tuple[dict[str, str], str] | None:
    """Parse the simple `key: value` frontmatter tonebank emits (values are JSON strings or bare)."""
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    if end == -1:
        return None
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.startswith((" ", "\t")):
            continue
        key, sep, val = line.partition(":")
        if not sep:
            return None
        val = val.strip()
        if val.startswith('"'):
            try:
                val = json.loads(val)
            except json.JSONDecodeError:
                return None
        meta[key.strip()] = val
    return meta, text[end + 5 :]


def validate_skill(path: Path) -> list[str]:
    """Return a list of problems (empty means valid)."""
    problems: list[str] = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        return [f"cannot read {path}: {e}"]
    parsed = parse_frontmatter(text)
    if parsed is None:
        return ["missing or malformed frontmatter (must start on line 1 with ---)"]
    meta, body = parsed
    name, desc = meta.get("name", ""), meta.get("description", "")
    if not name:
        problems.append("name is required")
    else:
        if len(name) > 64:
            problems.append(f"name is {len(name)} chars (max 64)")
        if not _NAME.match(name):
            problems.append("name must be lowercase letters, digits and single hyphens, not starting/ending with one")
        if name != path.parent.name:
            problems.append(f"name '{name}' must match directory '{path.parent.name}'")
    if not desc.strip():
        problems.append("description is required")
    elif len(desc) > 1024:
        problems.append(f"description is {len(desc)} chars (max 1024)")
    if "<" in desc or ">" in desc:
        problems.append("description must not contain angle brackets")
    unknown = sorted(set(meta) - ALLOWED_KEYS)
    if unknown:
        problems.append(f"unknown frontmatter key(s): {', '.join(unknown)}")
    if not body.strip():
        problems.append("body is empty")
    return problems
