"""Harvest pipeline: conversations in, ranked candidate rules out."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from . import candidates as cand
from .classify import assign_scope, classify_task
from .cluster import cluster_all
from .config import Config
from .detect import analyse
from .errors import UserError
from .models import Candidate, Conversation, Occurrence, Pair
from .parsers import parse_ts
from .redact import compile_names, redact


@dataclass
class HarvestResult:
    conversations: int = 0
    by_source: dict[str, int] = field(default_factory=dict)
    corrections: int = 0
    rules: int = 0
    skipped_long: int = 0
    skipped_undated: int = 0
    skipped_scope: int = 0
    warnings: list[str] = field(default_factory=list)
    candidates: list[Candidate] = field(default_factory=list)

    def stats(self) -> dict[str, int]:
        return {
            "conversations": self.conversations,
            "claude_ai": self.by_source.get("claude.ai", 0),
            "claude_code": self.by_source.get("claude-code", 0),
            "transcripts": self.by_source.get("transcript", 0),
            "corrections": self.corrections,
            "rules": self.rules,
            "candidates": len(self.candidates),
        }


def parse_since(value: str) -> datetime:
    dt = parse_ts(value.strip() if value else value)
    if dt is None:
        raise UserError(f"--since: cannot read '{value}' as a date (use YYYY-MM-DD)")
    return dt


def redact_rule(text: str, names) -> str:  # noqa: ANN001
    """Redact a rule exactly like every other harvested text: emails, URLs, phone numbers, money-like
    numbers and the names you list. A listed name inside a sign-off or banned phrase becomes [name], so
    type the literal value into candidates.md yourself if you want it in the skill."""
    return redact(text, names)


def harvest(
    convs: list[Conversation],
    cfg: Config,
    since: datetime | None = None,
    scopes: list[str] | None = None,
    min_seen: int = 1,
    promote: bool = True,
) -> HarvestResult:
    res = HarvestResult()
    names = compile_names(cfg.redact_names)
    if scopes:
        unknown = [s for s in scopes if s not in cfg.scope_order()]
        if unknown:
            raise UserError(f"--scope: unknown scope {', '.join(unknown)} (available: {', '.join(cfg.scope_order())})")
    occurrences: list[Occurrence] = []
    seen_ids: set[str] = set()
    for conv in convs:
        if conv.id in seen_ids:
            continue
        seen_ids.add(conv.id)
        if since is not None:
            if conv.created is None:
                res.skipped_undated += 1
                continue
            if conv.created < since:
                continue
        scope = assign_scope(conv, cfg)
        if scopes and scope not in scopes:
            res.skipped_scope += 1
            continue
        task = classify_task(conv)
        res.conversations += 1
        res.by_source[conv.source] = res.by_source.get(conv.source, 0) + 1
        found, long_n = analyse(conv, cfg.threshold)
        res.skipped_long += long_n
        title = redact(conv.title, names)
        date = conv.created.strftime("%Y-%m-%d") if conv.created else ""
        for tc in found:
            res.corrections += 1
            for r, tpair, sure in zip(tc.rules, tc.pairs, tc.sure or [False] * len(tc.rules), strict=False):
                res.rules += 1
                pair = None
                if tpair:
                    pair = Pair(redact(tpair.before, names), redact(tpair.after, names))
                occurrences.append(
                    Occurrence(redact_rule(r, names), conv.id, title, date, scope, task, tc.score, tc.cues, pair, sure)
                )
    found_c = cluster_all(occurrences, cfg.default_scope, cfg.similarity, promote=promote)
    res.candidates += [c for c in found_c if c.seen >= min_seen]
    order = cfg.scope_order()
    res.candidates.sort(
        key=lambda c: (
            cand.scope_rank(c.scope, order),
            c.scope,
            cand.task_rank(c.task),
            -c.seen,
            -c.occurrences,
            c.text.lower(),
        )
    )
    return res


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")
