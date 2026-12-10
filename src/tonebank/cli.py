"""Command line interface. Exit codes: 0 ok, 1 build conflicts/`--check` drift, 2 usage or input error."""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import shlex
import sys
import zipfile
from pathlib import Path

from . import __version__
from . import candidates as cand
from .build import (
    DRAFTS_FILE,
    STATE_FILE,
    build,
    item_disputes,
    load_drafts,
    load_edges,
    load_state,
    save_drafts,
)
from .config import DEFAULT_CONFIG, UNSCOPED, Config, load_config
from .errors import UserError
from .harvest import HarvestResult, harvest, parse_since, today
from .models import Conversation
from .parsers import default_claude_code_dir, load_claude_code, load_source
from .polish import make_polisher
from .recency import resolve as resolve_recency
from .scopes import describe, suggest_scopes, toml_block, write_scopes
from .stamp import atomic_write

DEFAULT_OUT = "tonebank"
EXIT_HELP = """exit codes:
  0  success
  1  build refused (files would be overwritten; use --force), --check found drift, a ticked rule sits under no
     `## Scope:` heading (so no skill can take it), nothing could be built, or --strict found a clash or ticked
     rules that contradict each other (without --strict those are listed and the build exits 0)
  2  usage or input error (bad path, bad config, nothing to do)
"""


def _err(msg: str) -> None:
    print(msg, file=sys.stderr)


def _add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--version", action="version", version=f"tonebank {__version__}")
    p.add_argument("--config", metavar="FILE", help="config file (default: ./tonebank.toml if it exists)")
    p.add_argument("--out", default=DEFAULT_OUT, metavar="DIR", help=f"working directory (default: {DEFAULT_OUT})")
    p.add_argument("--json", action="store_true", help="machine-readable output on stdout")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="tonebank",
        description="Turn the corrections you keep giving Claude into reusable style skills. Everything runs locally.",
        epilog=EXIT_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--version", action="version", version=f"tonebank {__version__}")
    sub = ap.add_subparsers(dest="command", metavar="<command>")

    h = sub.add_parser(
        "harvest",
        help="find corrections in your chats and write candidates.md",
        description="Read a claude.ai export (zip or folder), Claude Code sessions, or text transcripts, "
        "detect your corrections, and write a ranked candidates.md for you to review. "
        "Nothing is written into skills.",
        epilog=EXIT_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _add_common(h)
    h.add_argument(
        "source", nargs="*", help="export .zip, extracted folder, conversations.json, .jsonl, or transcript .md/.txt"
    )
    h.add_argument("--claude-code", action="store_true", help="also read Claude Code sessions")
    h.add_argument(
        "--claude-code-dir",
        metavar="DIR",
        help="Claude Code projects dir (default: ~/.claude/projects); implies --claude-code",
    )
    h.add_argument("--since", metavar="DATE", help="only conversations created on or after DATE (YYYY-MM-DD)")
    h.add_argument("--scope", action="append", metavar="NAME", help="only this scope (repeatable)")
    h.add_argument(
        "--no-promote",
        action="store_true",
        help="keep rules seen in 2+ scopes under each scope instead of promoting them to the default scope",
    )
    h.add_argument(
        "--min-seen", type=int, default=1, metavar="N", help="hide rules seen in fewer than N conversations (default 1)"
    )
    h.add_argument(
        "--redact-name", action="append", default=[], metavar="NAME", help="extra name to redact (repeatable)"
    )
    mode = h.add_mutually_exclusive_group()
    mode.add_argument("--merge", action="store_true", help="if candidates.md exists, keep its ticks and edited wording")
    mode.add_argument("--force", action="store_true", help="replace an existing candidates.md")
    h.add_argument("--dry-run", action="store_true", help="show what would be written, write nothing")
    h.set_defaults(func=cmd_harvest)

    sc = sub.add_parser(
        "scopes",
        help="suggest one scope per business from names that recur in your chats",
        description="Look for business or brand names that recur across your conversations and print them as "
        "[scopes.<name>] blocks for tonebank.toml. With --write the blocks are appended to the config file "
        "(created if missing; existing scopes are never changed). Run it before `harvest` if you run more than one business.",
        epilog=EXIT_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sc.add_argument("--version", action="version", version=f"tonebank {__version__}")
    sc.add_argument("--config", metavar="FILE", help="config file to read and write (default: ./tonebank.toml)")
    sc.add_argument("--json", action="store_true", help="machine-readable output on stdout")
    sc.add_argument("source", nargs="*", help="the same sources you give `harvest`")
    sc.add_argument("--claude-code", action="store_true", help="also read Claude Code sessions")
    sc.add_argument("--claude-code-dir", metavar="DIR", help="Claude Code projects dir; implies --claude-code")
    sc.add_argument("--write", action="store_true", help="append the suggestions to the config file")
    sc.set_defaults(func=cmd_scopes)

    b = sub.add_parser(
        "build",
        help="turn ticked rules into skills/<scope>-<task>-style/SKILL.md and STYLE.md",
        description="Read candidates.md and write one SKILL.md per scope and task that has ticked rules, "
        "plus STYLE.md and BUILD-CHANGELOG.md. Never overwrites a file it did not write or that you edited, "
        "unless --force.",
        epilog=EXIT_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _add_common(b)
    b.add_argument("--candidates", metavar="FILE", help="candidates file (default: <out>/candidates.md)")
    b.add_argument(
        "--skills-dir", metavar="DIR", help="where skill folders go (default: <out>/skills; e.g. ~/.claude/skills)"
    )
    b.add_argument("--dry-run", action="store_true", help="show what would be written, write nothing")
    b.add_argument("--check", action="store_true", help="like --dry-run, and exit 1 if anything would change (for CI)")
    b.add_argument(
        "--strict",
        action="store_true",
        help="exit 1 when a word is banned in one skill and asked for in another that loads with it, when a banned "
        "word is in accepted drafts, or when two ticked rules contradict each other",
    )
    b.add_argument("--force", action="store_true", help="overwrite files even if you edited them")
    b.add_argument(
        "--prune",
        action="store_true",
        help="delete skills tonebank wrote earlier that no longer have ticked rules (only if unedited)",
    )
    b.add_argument(
        "--no-examples", action="store_true", help="leave the 'Instead of / Write' excerpts out of the skills"
    )
    b.add_argument(
        "--split-by-task",
        action="store_true",
        help="one skill per scope and task type (default: one skill per scope with a section per task type)",
    )
    b.add_argument("--no-zip", action="store_true", help="do not write claude.ai upload zips to <out>/zips")
    b.add_argument(
        "--polish",
        action="store_true",
        help="tighten rule wording with one Anthropic API call per skill (needs ANTHROPIC_API_KEY; sends rule text only)",
    )
    b.add_argument("--model", metavar="ID", help="model for --polish (default from config, else claude-sonnet-5-5)")
    b.set_defaults(func=cmd_build)

    s = sub.add_parser(
        "stats",
        help="summarise the last harvest and build",
        description="Summarise candidates.md and the last build.",
        epilog=EXIT_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _add_common(s)
    s.add_argument("--candidates", metavar="FILE", help="candidates file (default: <out>/candidates.md)")
    s.set_defaults(func=cmd_stats)

    d = sub.add_parser(
        "demo",
        help="run the whole flow on the bundled invented data",
        description="Harvest the bundled invented export, build only the rules harvest pre-ticked (no edits), and "
        "print the result. Needs an empty or missing --out directory.",
        epilog=EXIT_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    d.add_argument("--version", action="version", version=f"tonebank {__version__}")
    d.add_argument(
        "--out", default="tonebank-demo", metavar="DIR", help="directory to write into (default: tonebank-demo)"
    )
    d.set_defaults(func=cmd_demo)
    return ap


# ------------------------------------------------------------------ helpers


def _load_sources(args: argparse.Namespace) -> tuple[list[Conversation], list[str]]:
    convs: list[Conversation] = []
    warnings: list[str] = []
    if not args.source and not (args.claude_code or args.claude_code_dir):
        raise UserError("give a source (export zip/folder, transcript) or --claude-code")
    for src in args.source:
        c, w = load_source(Path(src).expanduser())
        convs += c
        warnings += w
    if args.claude_code_dir:
        c, w = load_claude_code(Path(args.claude_code_dir).expanduser())  # explicit: a bad path is an error
        convs += c
        warnings += w
    elif args.claude_code:
        d = default_claude_code_dir()
        try:
            c, w = load_claude_code(d)
        except UserError as e:  # not everyone has Claude Code: carry on with the other sources
            warnings.append(f"--claude-code: {e}; continuing without it")
        else:
            convs += c
            warnings += w
    return convs, warnings


def _out_dir(value: str) -> Path:
    out = Path(value)
    if out.exists() and not out.is_dir():
        raise UserError(f"--out {value} is a file, not a folder; give a folder name such as ./tonebank-work")
    return out


def _print_warnings(warnings: list[str]) -> None:
    for w in warnings[:5]:
        _err(f"warning: {w}")
    if len(warnings) > 5:
        _err(f"warning: ... and {len(warnings) - 5} more")


def _skipped_note(about: dict[str, str]) -> str:
    return f" ({about['skipped']})" if about.get("skipped") else ""


def _summary(res: HarvestResult, items: list[cand.Item]) -> str:
    src = ", ".join(
        f"{n} {label}{'s' if plural and n != 1 else ''}"
        for label, plural, n in (
            ("claude.ai", False, res.by_source.get("claude.ai", 0)),
            ("Claude Code", False, res.by_source.get("claude-code", 0)),
            ("transcript", True, res.by_source.get("transcript", 0)),
        )
        if n
    )
    lines = [
        f"Read {res.conversations} conversation{'s' if res.conversations != 1 else ''}"
        + (f" ({src})." if src else "."),
        f"Found {res.corrections} correcting turn{'s' if res.corrections != 1 else ''}, "
        f"{res.rules} rule sentence{'s' if res.rules != 1 else ''}, "
        f"grouped into {len(res.candidates)} candidate rule{'s' if len(res.candidates) != 1 else ''}.",
    ]
    held = sum(1 for i in items if i.held)
    old = sum(1 for i in items if i.superseded)
    high = sum(1 for i in items if i.checked)
    loose = sum(1 for c in res.candidates if c.confidence == "high" and c.scope == UNSCOPED)
    if res.candidates:
        lines.append(
            f"{high} high-confidence rule{'s' if high != 1 else ''} pre-ticked; {len(res.candidates) - high} to review."
        )
    if old:
        lines.append(
            f"{old} older rule{'s were' if old != 1 else ' was'} replaced by a newer, contradicting rule of the same "
            "skill: the newer one is ticked, the older one is marked superseded (see 'Superseded by newer rules')."
        )
    if held:
        lines.append(
            f"{held} high-confidence rule{'s' if held != 1 else ''} contradict{'' if held != 1 else 's'} another "
            "rule of the same skill, with no clear newer one: left unticked and listed under 'Conflicts to resolve' "
            "in candidates.md."
        )
    if loose:
        lines.append(
            f"{loose} repeated rule{'s are' if loose != 1 else ' is'} in the unscoped section, unticked: "
            "add the missing business's keyword to tonebank.toml and harvest again."
        )
    if res.skipped_long:
        lines.append(f"Ignored {res.skipped_long} very long message(s) (over 1500 characters) as pasted material.")
    if res.skipped_undated:
        lines.append(f"Skipped {res.skipped_undated} conversation(s) with no date because --since was given.")
    return "\n".join(lines)


def _resolved_items(res: HarvestResult) -> tuple[list[cand.Item], list[str], list[str]]:
    """The candidates as items, with every contradiction inside one scope resolved: a clearly newer rule is ticked
    and the older one marked superseded; with no clear order both are left unticked (see `recency`)."""
    items = [
        cand.item_from_candidate(c, checked=c.confidence == "high" and c.scope != UNSCOPED) for c in res.candidates
    ]
    conflicts, superseded = resolve_recency(items)
    for it, c in zip(items, res.candidates, strict=True):
        if c.contested:  # a rule a later sentence may have taken back is never ticked, whatever else resolved
            it.checked = False
            it.confidence = "low"
    return items, res.retractions + conflicts, superseded


def _items_from(res: HarvestResult) -> list[cand.Item]:
    return _resolved_items(res)[0]


# ------------------------------------------------------------------ commands


def cmd_harvest(args: argparse.Namespace) -> int:
    cfg = load_config(args.config)
    cfg.redact_names += args.redact_name
    since = parse_since(args.since) if args.since else None
    if args.min_seen < 1:
        raise UserError("--min-seen must be 1 or more")
    out = _out_dir(args.out)
    path = out / "candidates.md"
    convs, warnings = _load_sources(args)
    res = harvest(convs, cfg, since, args.scope, args.min_seen, promote=not args.no_promote)
    if not res.conversations:
        _print_warnings(warnings)
        if since or args.scope:
            raise UserError("no conversations left after applying --since/--scope (check those options and the source)")
        raise UserError("the source has no conversations to read (check the path points at the right export)")
    items, conflicts, superseded = _resolved_items(res)
    note = ""
    exists = path.is_file()
    if exists and not (args.merge or args.force or args.dry_run):
        raise UserError(
            f"{path} already exists. Use --merge to keep your ticks and edited wording, "
            "or --force to replace it (or --dry-run to preview)."
        )
    if exists and args.merge:
        old, _ = cand.parse(path.read_text(encoding="utf-8"))
        items, matched, kept = cand.merge(old, items, cfg.similarity)
        note = f"Merged with the existing file: {matched} rule(s) kept your ticks/wording, {kept} older ticked or hand-written rule(s) retained."
    text = cand.render(
        items,
        res.stats(),
        cfg.scope_order(),
        list(dict.fromkeys(conflicts + item_disputes(items, existing=conflicts))),
        superseded,
    )
    if not args.dry_run:
        atomic_write(path, text)
        save_drafts(out / DRAFTS_FILE, res.drafts, res.edges)
    if args.json:
        print(
            json.dumps(
                {
                    "path": str(path),
                    "written": not args.dry_run,
                    "stats": res.stats(),
                    "candidates": [
                        {
                            "id": c.id,
                            "scope": c.scope,
                            "task": c.task,
                            "text": c.text,
                            "seen": c.seen,
                            "occurrences": c.occurrences,
                        }
                        for c in res.candidates
                    ],
                },
                indent=2,
            )
        )
        _print_warnings(warnings + res.warnings)
        return 0
    print(_summary(res, items))
    if not cfg.scopes:
        about: dict[str, str] = {}
        found = suggest_scopes(convs, info=about)
        if about.get("single") and not found:
            print(
                f"Found one business in {len(convs)} chats ({about['single']}), so scopes are not needed: "
                "every rule goes into one skill." + _skipped_note(about)
            )
        elif about.get("skipped") and not found:
            print(
                "No scopes suggested: " + about["skipped"] + ". Scopes are not needed: every rule goes into one skill."
            )
        elif len(found) == 1:
            print(
                f"Found one business in {len(convs)} chats ({found[0].keywords[0]}), so scopes are not needed: "
                "every rule goes into one skill."
            )
        elif found:
            print(
                describe(found, len(convs)).rstrip(".")
                + f". Add them to tonebank.toml with `tonebank scopes {_source_args(args)} --write`, "
                "then harvest again, so each business gets its own skill. If you are a freelancer and your rules are the same "
                "for every client, one skill is fine and you can skip this."
            )
    if note:
        print(note)
    if args.dry_run:
        print(f"Dry run: would {'update' if exists else 'write'} {path} ({len(items)} rules). Nothing written.")
        for it in items[:10]:
            print(f"  [{it.scope}/{it.task}] {it.text} (seen in {it.seen})")
        if len(items) > 10:
            print(f"  ... and {len(items) - 10} more")
    else:
        print(f"Wrote {path}")
        print(
            'Next: open it, check the pre-ticked rules and tick any you want from "Review these", then run `tonebank build`.'
        )
    _print_warnings(warnings + res.warnings)
    return 0


def _source_args(args: argparse.Namespace) -> str:
    parts = [shlex.quote(x) for x in getattr(args, "source", None) or []]
    if getattr(args, "claude_code_dir", None):
        parts += ["--claude-code-dir", shlex.quote(args.claude_code_dir)]
    elif getattr(args, "claude_code", False):
        parts.append("--claude-code")
    return " ".join(parts) or "<your export>"


def cmd_scopes(args: argparse.Namespace) -> int:
    cfg = load_config(args.config)
    convs, warnings = _load_sources(args)
    about: dict[str, str] = {}
    found = suggest_scopes(convs, cfg, info=about)
    path = Path(args.config) if args.config else Path(DEFAULT_CONFIG)
    if args.json:
        print(
            json.dumps(
                {"scopes": [{"name": f.name, "keywords": f.keywords, "conversations": f.conversations} for f in found]},
                indent=2,
            )
        )
        if args.write:
            write_scopes(path, found)
        _print_warnings(warnings)
        return 0
    if not found and about.get("single"):
        print(
            f"Found one business in {len(convs)} conversations ({about['single']}); it is in most of them, so scopes "
            "are not needed: run `tonebank harvest` and every rule goes into one skill." + _skipped_note(about)
        )
        _print_warnings(warnings)
        return 0
    if not found and about.get("skipped"):
        print(
            "No scopes suggested: " + about["skipped"] + ". Scopes are not needed: run `tonebank harvest` and every "
            "rule goes into one skill."
        )
        _print_warnings(warnings)
        return 0
    if not found:
        print(
            f"No recurring business names found in {len(convs)} conversations. Add [scopes.<name>] to {path} by hand."
        )
        _print_warnings(warnings)
        return 0
    if len(found) == 1:
        print(
            f"Found one business in {len(convs)} conversations ({found[0].keywords[0]}), so scopes are not needed: "
            "run `tonebank harvest` and every rule goes into one skill. Nothing was written; add "
            "[scopes.<name>] to tonebank.toml by hand if you want a scope anyway." + _skipped_note(about)
        )
        _print_warnings(warnings)
        return 0
    print(describe(found, len(convs)))
    print()
    print(toml_block(found).rstrip())
    print()
    if args.write:
        n = write_scopes(path, found)
        ran = (_out_dir(getattr(args, "out", "tonebank")) / "candidates.md").is_file()
        then = "then re-run `tonebank harvest --merge`" if ran else "then run `tonebank harvest`"
        print(f"Wrote {n} scope(s) to {path}. Check the keywords, {then}.")
    else:
        print(f"Add them to {path} with `tonebank scopes {_source_args(args)} --write` (or paste the blocks above).")
    _print_warnings(warnings)
    return 0


def _read_items(path: Path) -> tuple[list[cand.Item], dict[str, int]]:
    if not path.is_file():
        raise UserError(f"{path} not found; run `tonebank harvest` first")
    return cand.parse(path.read_text(encoding="utf-8"))


def cmd_build(args: argparse.Namespace) -> int:
    cfg: Config = load_config(args.config)
    out = _out_dir(args.out)
    path = Path(args.candidates) if args.candidates else out / "candidates.md"
    if not path.is_file():
        raise UserError(f"{path} not found; run `tonebank harvest` first")
    items, _, ignored = cand.parse_all(path.read_text(encoding="utf-8"))
    unplaced = [f"not under any `## Scope:` heading, so in no skill: {t}" for t in ignored]
    drafts = load_drafts(path.parent / DRAFTS_FILE)
    edges = load_edges(path.parent / DRAFTS_FILE)
    skills_dir = Path(args.skills_dir).expanduser() if args.skills_dir else out / "skills"
    polish = None
    if args.polish:
        polish = make_polisher(args.model or cfg.polish_model, lambda m: _err(f"warning: {m}"), names=cfg.redact_names)
    dry = args.dry_run or args.check
    rep = build(
        items,
        cfg,
        out,
        skills_dir,
        force=args.force,
        prune=args.prune,
        dry_run=dry,
        today=today(),
        polish=polish,
        examples=not args.no_examples,
        zips=not args.no_zip,
        split_by_task=args.split_by_task,
        unplaced=unplaced,
        drafts=drafts,
        edges=edges,
    )
    code = 0
    if (
        rep.conflicts
        or rep.unplaced
        or not rep.skills
        or args.check
        and rep.would_change
        or args.strict
        and (rep.clashes or rep.disputes or any(n.startswith("dropped from") for n in rep.notes))
    ):
        code = 1
    if args.json:
        print(
            json.dumps(
                {
                    "skills": rep.skills,
                    "written": rep.written,
                    "unchanged": rep.unchanged,
                    "removed": rep.removed,
                    "retired": rep.retired,
                    "conflicts": rep.conflicts,
                    "changes": rep.changes,
                    "notes": rep.notes,
                    "clashes": rep.clashes,
                    "disputes": rep.disputes,
                    "left_out": list(dict.fromkeys(rep.left_out)),
                    "skipped": rep.skipped,
                    "unplaced": rep.unplaced,
                    "dry_run": dry,
                },
                indent=2,
            )
        )
        return code
    if rep.conflicts:
        _err("Refusing to overwrite files that tonebank did not write or that you have edited:")
        for c in rep.conflicts:
            _err(f"  {c}")
        _err("Nothing was written. Move them, or run again with --force to overwrite.")
        return 1
    for n in rep.notes:
        _err(f"note: {n}")
    for c in rep.clashes:
        _err(f"warning: {c}")
    for sk in rep.skipped:
        _err(f"note: {sk}")
    if rep.disputes:
        _err("Conflicts to resolve (neither rule is in the built skill; untick one of each pair):")
        for d in rep.disputes:
            _err(f"  {d}")
    if rep.unplaced:
        _err(f"{len(rep.unplaced)} ticked rule(s) were not applied:")
        for u in rep.unplaced:
            _err(f"  {u}")
    verb = "Would write" if dry else "Wrote"
    for w in rep.written:
        print(f"{verb} {w}")
    for r in rep.removed:
        print(f"{'Would remove' if dry else 'Removed'} {r}")
    for r in rep.retired:
        print(f"Kept {r}: no ticked rules any more. It is still active; run with --prune to delete it.")
    left_out = len(dict.fromkeys(rep.left_out)) + len(rep.unplaced)
    if not rep.written and not rep.removed:
        if left_out:
            print(f"No changes to the skills, but {left_out} ticked rule(s) are not in them (listed above).")
        else:
            print("No changes: skills already match the ticked rules.")
    elif rep.changes:
        print("Changes since the last build:")
        for ln in rep.changes:
            print(f"  {ln}")
    if dry and not args.check:
        print("Dry run: nothing written.")
    if args.check and rep.would_change:
        _err("check failed: skills are out of date with candidates.md (run `tonebank build`)")
    if args.strict and rep.clashes:
        _err(f"--strict: {len(rep.clashes)} word(s) are banned in one skill and asked for in another it loads with")
    if args.strict and rep.disputes:
        _err(
            f"--strict: {len(dict.fromkeys(rep.left_out))} ticked rule(s) were left out because they contradict another"
        )
    if args.strict and (drops := [n for n in rep.notes if n.startswith("dropped from")]):
        _err(f"--strict: {len(drops)} ticked rule(s) were dropped by the build, and nothing in candidates.md says so:")
        for n in drops:
            _err(f"  {n}")
    if rep.unplaced:
        _err("Exit 1: a ticked rule was not applied. Move it under a `## Scope:` heading in candidates.md.")
    return code


def cmd_stats(args: argparse.Namespace) -> int:
    out = _out_dir(args.out)
    path = Path(args.candidates) if args.candidates else out / "candidates.md"
    items, hs = _read_items(path)
    state = load_state(out)
    accepted = [i for i in items if i.checked]
    by_group: dict[str, dict[str, int]] = {}
    for i in items:
        g = by_group.setdefault(f"{i.scope}/{i.task}", {"rules": 0, "accepted": 0})
        g["rules"] += 1
        g["accepted"] += int(i.checked)
    top = sorted((i for i in items if i.seen), key=lambda i: -(i.seen or 0))[:5]
    data = {
        "harvest": hs,
        "rules": len(items),
        "accepted": len(accepted),
        "groups": by_group,
        "top": [{"text": i.text, "seen": i.seen, "scope": i.scope, "task": i.task} for i in top],
        "built_skills": sorted(state["skills"]),
        "builds": state["build"],
    }
    if args.json:
        print(json.dumps(data, indent=2))
        return 0
    if hs:
        n_conv, n_corr = hs.get("conversations", 0), hs.get("corrections", 0)
        print(
            f"Harvested {n_conv} conversation{'s' if n_conv != 1 else ''} "
            f"(claude.ai {hs.get('claude_ai', 0)}, Claude Code {hs.get('claude_code', 0)}, "
            f"transcripts {hs.get('transcripts', 0)}); {n_corr} correcting turn{'s' if n_corr != 1 else ''}."
        )
    print(f"Candidate rule{'s' if len(items) != 1 else ''}: {len(items)} ({len(accepted)} accepted)")
    for g, v in sorted(by_group.items()):
        print(f"  {g}: {v['rules']} rule{'s' if v['rules'] != 1 else ''}, {v['accepted']} accepted")
    if top:
        print("Most repeated:")
        for i in top:
            print(f"  seen in {i.seen} [{i.scope}/{i.task}]: {i.text}")
    print(f"Built skills: {len(state['skills'])} (build #{state['build']})")
    for n in sorted(state["skills"]):
        print(f"  {n}")
    return 0


def _examples_dir() -> Path:
    here = Path(__file__).resolve().parent
    for p in (here / "_examples", here.parents[1] / "examples"):
        if (p / "claude-export.zip").is_file():
            return p
    raise UserError("bundled examples not found (broken install?)")


def cmd_demo(args: argparse.Namespace) -> int:
    out = _out_dir(args.out)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise UserError(f"{out} already exists and is not empty; choose another --out or remove it")
    ex = _examples_dir()
    cfg = load_config(ex / "tonebank.toml")
    convs, warnings = load_source(ex / "claude-export.zip")
    c2, w2 = load_claude_code(ex / "claude-code")
    convs += c2
    res = harvest(convs, cfg)
    items, conflicts, superseded = _resolved_items(res)
    out.mkdir(parents=True, exist_ok=True)
    cpath = out / "candidates.md"
    text = cand.render(
        items,
        res.stats(),
        cfg.scope_order(),
        list(dict.fromkeys(conflicts + item_disputes(items, existing=conflicts))),
        superseded,
    )
    atomic_write(cpath, text)
    print(_summary(res, items))
    print("Demo only: no edits made, so only the pre-ticked (high-confidence) rules are built.")
    print()
    print(f"== {cpath} (excerpt) ==")
    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("## Scope: everywhere")), 0)
    print("\n".join(lines[:12]))
    print("...")
    review = next((i for i, ln in enumerate(lines) if ln == "#### Review these"), None)
    if review is not None:
        print("\n".join(lines[review : review + 7]))
        print("...")
    print("\n".join(lines[start : start + 17]))
    print("...")
    print()
    rep = build(items, cfg, out, out / "skills", today=today())
    print(f"== tonebank build: wrote {len(rep.written)} files ==")
    for w in rep.written:
        print(f"  {w}")
    print()
    first = out / "skills" / "everywhere-style" / "SKILL.md"
    print(f"== {first} ==")
    print(first.read_text(encoding="utf-8").rstrip())
    print()
    zpath = out / "zips" / "everywhere-style.zip"
    with zipfile.ZipFile(zpath) as zf:
        print(f"== {zpath} (upload it at claude.ai: Customize > Skills) ==")
        for n in zf.namelist():
            print(f"  {n}")
    print()
    print("Note: the bundled Claude Code session contains one deliberately malformed line; it is skipped.")
    return 0


def _fail(args: argparse.Namespace, error: Exception) -> int:
    """A user error: a message on stderr, and with --json also {"error": ...} on stdout, so a script can read it."""
    _err(f"tonebank: error: {error}")
    if getattr(args, "json", False):
        print(json.dumps({"error": str(error)}))
    return 2


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            with contextlib.suppress(ValueError, OSError):
                stream.reconfigure(encoding="utf-8", errors="replace")
    ap = build_parser()
    args = ap.parse_args(argv)
    if not getattr(args, "command", None):
        ap.print_help()
        return 2
    try:
        return int(args.func(args))
    except KeyboardInterrupt:
        _err("tonebank: interrupted; files already written are complete (writes are atomic)")
        return 130
    except BrokenPipeError:
        # e.g. `tonebank demo | head`: stop quietly, and keep the interpreter from complaining at exit
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    except UserError as e:
        return _fail(args, e)
    except (OSError, UnicodeError) as e:
        return _fail(args, e)


__all__ = ["main", "build_parser", "STATE_FILE"]
