"""Optional tonebank.toml: scopes, redaction names and tuning knobs."""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .errors import UserError
from .redact import compile_name_parts
from .textfold import ascii_letters

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - exercised on Python 3.10 only
    import tomli as tomllib

DEFAULT_CONFIG = "tonebank.toml"
UNSCOPED = "unscoped"  # chats that match none of the configured scopes (only when scopes are configured)
_KNOWN = {"redact_names", "threshold", "similarity", "default_scope", "polish_model", "scopes"}


def slug(value: str, max_len: int = 40) -> str:
    """Lowercase, hyphen-separated, safe for a skill name part."""
    folded = ascii_letters(value).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-z0-9]+", "-", folded.lower()).strip("-")
    s = s[:max_len].strip("-")
    return s or "scope"


@dataclass
class Config:
    scopes: dict[str, list[str]] = field(default_factory=dict)  # insertion order = config order
    redact_names: list[str] = field(default_factory=list)
    threshold: int = 3
    similarity: float = 0.5
    default_scope: str = "everywhere"
    polish_model: str = "claude-sonnet-5-5"
    proper_scopes: set[str] = field(
        default_factory=set
    )  # scopes whose keywords match only as a name, not a common word

    def scope_order(self) -> list[str]:
        return [*self.scopes, self.default_scope, *([UNSCOPED] if self.scopes else [])]


def _expect(cond: bool, msg: str) -> None:
    if not cond:
        raise UserError(msg)


def parse_config(data: dict[str, Any], where: str = DEFAULT_CONFIG) -> Config:
    cfg = Config()
    unknown = sorted(set(data) - _KNOWN)
    _expect(not unknown, f"{where}: unknown key(s): {', '.join(unknown)}")
    if "redact_names" in data:
        v = data["redact_names"]
        _expect(
            isinstance(v, list) and all(isinstance(x, str) for x in v),
            f"{where}: redact_names must be a list of strings",
        )
        cfg.redact_names = list(v)
    if "threshold" in data:
        v = data["threshold"]
        _expect(
            isinstance(v, int) and not isinstance(v, bool) and v >= 1,
            f"{where}: threshold must be an integer >= 1",
        )
        cfg.threshold = v
    if "similarity" in data:  # no longer used (rules are not merged); still read so an older tonebank.toml loads
        v = data["similarity"]
        _expect(
            isinstance(v, (int, float)) and not isinstance(v, bool) and 0 < v <= 1,
            f"{where}: similarity must be a number in (0, 1]",
        )
        cfg.similarity = float(v)
    if "default_scope" in data:
        v = data["default_scope"]
        _expect(isinstance(v, str) and bool(v.strip()), f"{where}: default_scope must be a non-empty string")
        cfg.default_scope = v.strip()
    if "polish_model" in data:
        v = data["polish_model"]
        _expect(isinstance(v, str) and bool(v.strip()), f"{where}: polish_model must be a non-empty string")
        cfg.polish_model = v.strip()
    scopes = data.get("scopes", {})
    _expect(isinstance(scopes, dict), f"{where}: [scopes] must be a table")
    seen: dict[str, str] = {slug(cfg.default_scope): cfg.default_scope, slug(UNSCOPED): UNSCOPED}
    for name, body in scopes.items():
        _expect(isinstance(body, dict), f"{where}: [scopes.{name}] must be a table")
        extra = sorted(set(body) - {"keywords", "proper_noun"})
        _expect(not extra, f"{where}: [scopes.{name}] has unknown key(s): {', '.join(extra)}")
        proper = body.get("proper_noun", False)
        _expect(isinstance(proper, bool), f"{where}: [scopes.{name}] proper_noun must be true or false")
        kws = body.get("keywords")
        _expect(
            isinstance(kws, list) and bool(kws) and all(isinstance(k, str) and k.strip() for k in kws),
            f'{where}: [scopes.{name}] needs keywords = ["...", ...] (non-empty list of strings)',
        )
        s = slug(name)
        _expect(
            s not in seen,
            f"{where}: scope '{name}' clashes with '{seen.get(s)}' (both become the skill name part '{s}')",
        )
        seen[s] = name
        cfg.scopes[name] = [k.strip() for k in kws]
        if proper:
            cfg.proper_scopes.add(name)
    check_scope_names(cfg, where)
    return cfg


def check_scope_names(cfg: Config, where: str = DEFAULT_CONFIG) -> None:
    """A scope name is printed in candidates.md and becomes a skill heading, folder and zip name, so a name from
    `redact_names` cannot be one. The message does not repeat the name."""
    pat = compile_name_parts(cfg.redact_names)
    if pat is None:
        return
    for n, name in enumerate([*cfg.scopes, cfg.default_scope], 1):
        if pat.sub("[name]", name) != name or pat.sub("[name]", slug(name)) != slug(name):
            which = "default_scope" if n > len(cfg.scopes) else f"scope number {n} under [scopes]"
            raise UserError(
                f"{where}: {which} holds a name from redact_names; a scope name is written to candidates.md, "
                "skill headings, folders and zips, so rename it"
            )


def load_config(path: str | Path | None) -> Config:
    """Load `path`; with None, use ./tonebank.toml if present, else defaults."""
    if path is None:
        p = Path(DEFAULT_CONFIG)
        if not p.is_file():
            return Config()
    else:
        p = Path(path)
        if not p.is_file():
            raise UserError(f"config file not found: {p}")
    try:
        data = tomllib.loads(p.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise UserError(f"{p}: invalid TOML: {e}") from e
    except (OSError, UnicodeDecodeError) as e:
        raise UserError(f"cannot read {p}: {e}") from e
    return parse_config(data, str(p))
