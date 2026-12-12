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
from .build import STATE_FILE, build, load_state
from .config import DEFAULT_CONFIG, UNSCOPED, Config, load_config
from .errors import UserError
from .harvest import HarvestResult, harvest, parse_since, today
from .models import Conversation
from .parsers import default_claude_code_dir, load_claude_code, load_source
from .polish import make_polisher
from .redact import compile_names
from .scopes import describe, suggest_scopes, toml_block, write_scopes
from .stamp import atomic_write

DEFAULT_OUT = "tonebank"
EXIT_HELP = """exit codes:
  0  success
  1  build refused (files would be overwritten; use --force), --check found drift, a ticked rule sits under no
     `## Scope:` heading (so no skill can take it), or nothing could be built
  2  usage or input error (bad path, bad config, nothing to do)
"""


_NAMES = None  # compiled `redact_names`, set by the commands that print text taken from your chats


def _hide(msg: str) -> str:
    """A name you listed in redact_names never reaches the terminal, in any message."""
    return _NAMES.sub("[name]", msg) if _NAMES is not None else msg


def _err(msg: str) -> None:
    print(_hide(msg), file=sys.stderr)


def say(msg: str = "") -> None:
    print(_hide(msg))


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
        help="list every sentence you wrote in your chats, by scope and in time order, in candidates.md",
        description="Read a claude.ai export (zip or folder), Claude Code sessions, or text transcripts, "
        "and write candidates.md: for each scope, every sentence you wrote, oldest first, with its date and chat title. "
        "Nothing is judged or ticked: you, or the coding agent helping you, tick the lines that are rules "
        "(`tonebank guide`). Nothing is written into skills.",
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
    h.add_argument("--since", metavar="DATE", help="only sentences written on or after DATE (YYYY-MM-DD, UTC)")
    h.add_argument(
        "--keep-all",
        action="store_true",
        help="deprecated and ignored: harvest lists every sentence, greetings and thanks included",
    )
    h.add_argument("--scope", action="append", metavar="NAME", help="only this scope (repeatable)")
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
        help="turn ticked lines into skills/<scope>-style/SKILL.md and STYLE.md",
        description="Read candidates.md and write one SKILL.md per scope that has ticked lines (one skill per scope and "
        "kind of writing with --split-by-task), plus STYLE.md and BUILD-CHANGELOG.md. Never overwrites a file it did not write or that you edited, "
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
    b.add_argument("--force", action="store_true", help="overwrite files even if you edited them")
    b.add_argument(
        "--prune",
        action="store_true",
        help="delete skills tonebank wrote earlier that no longer have ticked rules (only if unedited)",
    )
    b.add_argument(
        "--split-by-task",
        action="store_true",
        help="one skill per scope and kind of writing (default: one skill per scope with a section per kind of writing)",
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
        description="Harvest the bundled invented export, tick the lines that were said in two or more chats (a stand-in "
        "for the reader; harvest itself ticks nothing), build them, and print the result. Needs an empty or missing --out directory.",
        epilog=EXIT_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    d.add_argument("--version", action="version", version=f"tonebank {__version__}")
    d.add_argument(
        "--out", default="tonebank-demo", metavar="DIR", help="directory to write into (default: tonebank-demo)"
    )
    d.set_defaults(func=cmd_demo)

    g = sub.add_parser(
        "guide",
        help="print the guide that tells a coding agent how to read candidates.md and which boxes to tick",
        description="Print the agent guide (the same text as AGENTS.md in the repository).",
        epilog=EXIT_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    g.add_argument("--version", action="version", version=f"tonebank {__version__}")
    g.set_defaults(func=cmd_guide)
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


def _summary(res: HarvestResult, items: list[cand.Item], names=None, warnings: int = 0) -> str:  # noqa: ANN001
    src = ", ".join(
        f"{n} {label}{'s' if plural and n != 1 else ''}"
        for label, plural, n in (
            ("claude.ai", False, res.by_source.get("claude.ai", 0)),
            ("Claude Code", False, res.by_source.get("claude-code", 0)),
            ("transcript", True, res.by_source.get("transcript", 0)),
        )
        if n
    )
    n_l = len(res.lines)
    lines = [
        f"Read {res.conversations} conversation{'s' if res.conversations != 1 else ''}"
        + (f" ({src})." if src else "."),
        f"Listed {n_l} line{'s' if n_l != 1 else ''} from {res.sentences} sentence{'s' if res.sentences != 1 else ''} "
        f"you wrote, in {res.scopes} scope{'s' if res.scopes != 1 else ''}, oldest first. Nothing is left out; "
        "identical sentences share one line with every date.",
        "Nothing is ticked: you, or your coding agent (`tonebank guide`), tick the lines that are rules.",
    ]
    ticked = sum(1 for i in items if i.checked)
    if ticked:
        lines.append(
            f"{ticked} box{'es are' if ticked != 1 else ' is'} ticked in the file now: --merge kept your ticks."
        )
    loose = sum(1 for s in res.lines if s.scope == UNSCOPED)
    if loose:
        lines.append(
            f"{loose} line{'s are' if loose != 1 else ' is'} in the unscoped section: "
            "add the missing business's keyword to tonebank.toml and harvest again."
        )
    if res.skipped_undated:
        lines.append(f"Skipped {res.skipped_undated} message(s) with no date because --since was given.")
    if warnings:
        lines.append(
            f"{warnings} warning{'s' if warnings != 1 else ''} about files or lines that were not read: see above."
        )
    return "\n".join(lines)


def _items_from(res: HarvestResult) -> list[cand.Item]:
    return [cand.item_from_line(s) for s in res.lines]


# ------------------------------------------------------------------ commands


def cmd_harvest(args: argparse.Namespace) -> int:
    global _NAMES
    cfg = load_config(args.config)
    cfg.redact_names += args.redact_name
    _NAMES = compile_names(cfg.redact_names)
    since = parse_since(args.since) if args.since else None
    out = _out_dir(args.out)
    path = out / "candidates.md"
    convs, warnings = _load_sources(args)
    res = harvest(convs, cfg, since, args.scope, args.keep_all)
    if not res.conversations:
        _print_warnings(warnings)
        if since or args.scope:
            raise UserError("no conversations left after applying --since/--scope (check those options and the source)")
        raise UserError("the source has no conversations to read (check the path points at the right export)")
    items = _items_from(res)
    note = ""
    exists = path.is_file()
    if exists and not (args.merge or args.force or args.dry_run):
        raise UserError(
            f"{path} already exists. Use --merge to keep your ticks and edited wording, "
            "or --force to replace it (or --dry-run to preview)."
        )
    if exists and args.merge:
        old, _ = cand.parse(path.read_text(encoding="utf-8"))
        items, matched, kept = cand.merge(old, items)
        note = f"Merged with the existing file: {matched} line(s) kept your ticks and wording, {kept} older ticked or hand-written line(s) retained."
    text = cand.render(items, res.stats(), cfg.scope_order())
    if not args.dry_run:
        atomic_write(path, text)
    if args.json:
        say(
            json.dumps(
                {
                    "path": str(path),
                    "written": not args.dry_run,
                    "stats": res.stats(),
                    "lines": [
                        {
                            "id": c.id,
                            "scope": c.scope,
                            "text": c.text,
                            "dates": c.dates,
                            "chats": c.chats,
                            "topic_guess": c.topic,
                        }
                        for c in res.lines
                    ],
                },
                indent=2,
            )
        )
        _print_warnings(warnings + res.warnings)
        return 0
    say(_summary(res, items, warnings=len(warnings)))
    if not cfg.scopes:
        about: dict[str, str] = {}
        found = suggest_scopes(convs, info=about)
        if about.get("single") and not found:
            say(
                f"Found one business in {len(convs)} chats ({about['single']}), so scopes are not needed: "
                "every rule goes into one skill." + _skipped_note(about)
            )
        elif about.get("skipped") and not found:
            say("No scopes suggested: " + about["skipped"] + ". Scopes are not needed: every rule goes into one skill.")
        elif len(found) == 1:
            say(
                f"Found one business in {len(convs)} chats ({found[0].keywords[0]}), so scopes are not needed: "
                "every rule goes into one skill."
            )
        elif found:
            say(
                describe(found, len(convs)).rstrip(".")
                + f". Add them to tonebank.toml with `tonebank scopes {_source_args(args)} --write`, "
                "then harvest again, so each business gets its own skill. If you are a freelancer and your rules are the same "
                "for every client, one skill is fine and you can skip this."
            )
    if note:
        say(note)
    if args.dry_run:
        say(f"Dry run: would {'update' if exists else 'write'} {path} ({len(items)} lines). Nothing written.")
        for it in items[:10]:
            say(f"  [{it.scope}] {it.date or 'undated'} {it.text}")
        if len(items) > 10:
            say(f"  ... and {len(items) - 10} more")
    else:
        say(f"Wrote {path}")
        say(
            "Next: read the list from top to bottom and tick the lines that are rules that hold now (an agent can "
            "do it: run `tonebank guide`), then run `tonebank build`."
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
    global _NAMES
    cfg = load_config(args.config)
    _NAMES = compile_names(cfg.redact_names)
    convs, warnings = _load_sources(args)
    about: dict[str, str] = {}
    found = suggest_scopes(convs, cfg, info=about)
    path = Path(args.config) if args.config else Path(DEFAULT_CONFIG)
    if args.json:
        say(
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
        say(
            f"Found one business in {len(convs)} conversations ({about['single']}); it is in most of them, so scopes "
            "are not needed: run `tonebank harvest` and every rule goes into one skill." + _skipped_note(about)
        )
        _print_warnings(warnings)
        return 0
    if not found and about.get("skipped"):
        say(
            "No scopes suggested: " + about["skipped"] + ". Scopes are not needed: run `tonebank harvest` and every "
            "rule goes into one skill."
        )
        _print_warnings(warnings)
        return 0
    if not found:
        say(f"No recurring business names found in {len(convs)} conversations. Add [scopes.<name>] to {path} by hand.")
        _print_warnings(warnings)
        return 0
    if len(found) == 1:
        say(
            f"Found one business in {len(convs)} conversations ({found[0].keywords[0]}), so scopes are not needed: "
            "run `tonebank harvest` and every rule goes into one skill. Nothing was written; add "
            "[scopes.<name>] to tonebank.toml by hand if you want a scope anyway." + _skipped_note(about)
        )
        _print_warnings(warnings)
        return 0
    say(describe(found, len(convs)))
    say()
    say(toml_block(found).rstrip())
    say()
    if args.write:
        n = write_scopes(path, found)
        ran = (_out_dir(getattr(args, "out", "tonebank")) / "candidates.md").is_file()
        then = "then re-run `tonebank harvest --merge`" if ran else "then run `tonebank harvest`"
        say(f"Wrote {n} scope(s) to {path}. Check the keywords, {then}.")
    else:
        say(f"Add them to {path} with `tonebank scopes {_source_args(args)} --write` (or paste the blocks above).")
    _print_warnings(warnings)
    return 0


def _read_items(path: Path) -> tuple[list[cand.Item], dict[str, int]]:
    if not path.is_file():
        raise UserError(f"{path} not found; run `tonebank harvest` first")
    return cand.parse(path.read_text(encoding="utf-8"))


def cmd_build(args: argparse.Namespace) -> int:
    global _NAMES
    cfg: Config = load_config(args.config)
    _NAMES = compile_names(cfg.redact_names)
    out = _out_dir(args.out)
    path = Path(args.candidates) if args.candidates else out / "candidates.md"
    if not path.is_file():
        raise UserError(f"{path} not found; run `tonebank harvest` first")
    items, _, ignored = cand.parse_all(path.read_text(encoding="utf-8"))
    unplaced = [f"not under any `## Scope:` heading, so in no skill: {t}" for t in ignored]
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
        zips=not args.no_zip,
        split_by_task=args.split_by_task,
        unplaced=unplaced,
    )
    code = 0
    if rep.conflicts or rep.unplaced or not rep.skills or args.check and rep.would_change:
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
    left_out = len(rep.unplaced)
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
    if rep.unplaced:
        _err("Exit 1: a ticked rule was not applied. Move it under a `## Scope:` heading in candidates.md.")
    return code


def cmd_stats(args: argparse.Namespace) -> int:
    out = _out_dir(args.out)
    path = Path(args.candidates) if args.candidates else out / "candidates.md"
    items, hs = _read_items(path)
    state = load_state(out)
    accepted = [i for i in items if i.checked]
    by_scope: dict[str, dict[str, int]] = {}
    for i in items:
        g = by_scope.setdefault(i.scope, {"lines": 0, "ticked": 0})
        g["lines"] += 1
        g["ticked"] += int(i.checked)
    top = sorted((i for i in items if i.times > 1), key=lambda i: -i.times)[:5]
    data = {
        "harvest": hs,
        "lines": len(items),
        "ticked": len(accepted),
        "scopes": by_scope,
        "most_repeated": [{"text": i.text, "times": i.times, "scope": i.scope} for i in top],
        "built_skills": sorted(state["skills"]),
        "builds": state["build"],
    }
    if args.json:
        say(json.dumps(data, indent=2))
        return 0
    if hs:
        n_conv = hs.get("conversations", 0)
        say(
            f"Harvested {n_conv} conversation{'s' if n_conv != 1 else ''} "
            f"(claude.ai {hs.get('claude_ai', 0)}, Claude Code {hs.get('claude_code', 0)}, "
            f"transcripts {hs.get('transcripts', 0)}); {hs.get('sentences', 0)} sentences."
        )
    say(f"Line{'s' if len(items) != 1 else ''}: {len(items)} ({len(accepted)} ticked)")
    for g, v in sorted(by_scope.items()):
        say(f"  {g}: {v['lines']} line{'s' if v['lines'] != 1 else ''}, {v['ticked']} ticked")
    if top:
        say("Said most often:")
        for i in top:
            say(f"  {i.times} times [{i.scope}]: {i.text}")
    say(f"Built skills: {len(state['skills'])} (build #{state['build']})")
    for n in sorted(state["skills"]):
        say(f"  {n}")
    return 0


def cmd_guide(args: argparse.Namespace) -> int:
    from importlib.resources import files

    sys.stdout.write(files("tonebank").joinpath("guide.md").read_text(encoding="utf-8"))
    return 0


def _examples_dir() -> Path:
    here = Path(__file__).resolve().parent
    for p in (here / "_examples", here.parents[1] / "examples"):
        if (p / "claude-export.zip").is_file():
            return p
    raise UserError("bundled examples not found (broken install?)")


# What a reader would tick in the bundled invented data: the latest line on each point, chosen by hand. Real
# harvests tick nothing; the demo needs ticks to have something to build.
DEMO_REWORD = {("bakery", "And no hashtags."): "No hashtags."}
DEMO_TICKS = {
    ("bakery", "Stop opening with 'I hope this finds you well'."): "general",
    ("bakery", "Keep it under 30 words."): "email",
    ("bakery", "That's too formal, more casual please."): "general",
    ("bakery", "No emojis please."): "social",
    ("bakery", "And no hashtags."): "social",
    ("bike-shop", "Stop using 'I hope this finds you well'."): "general",
    ("bike-shop", "Sign off with 'Cheers, [name]'."): "email",
    ("bike-shop", "No exclamation marks."): "general",
    ("bike-shop", "I want it more casual."): "general",
    ("bike-shop", "No emojis in commit messages."): "code",
}


def _demo_tick(items: list[cand.Item]) -> int:
    n = 0
    for it in items:
        writing = DEMO_TICKS.get((it.scope, it.text))
        if writing:
            it.checked, it.writing = True, writing
            it.text = DEMO_REWORD.get((it.scope, it.text), it.text)
            n += 1
    return n


def _demo_excerpt(lines: list[str]) -> list[str]:
    """Whole lines of the list around the first ticked line: three before it, three after it."""
    starts = [n for n, ln in enumerate(lines) if ln.startswith("- [")]
    k = next((n for n, i in enumerate(starts) if lines[i].startswith("- [x]")), 0)
    a = starts[max(k - 3, 0)]
    b = starts[min(k + 4, len(starts) - 1)]
    return lines[a:b]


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
    items = _items_from(res)
    out.mkdir(parents=True, exist_ok=True)
    cpath = out / "candidates.md"
    print(_summary(res, items))
    ticked = _demo_tick(items)
    text = cand.render(items, res.stats(), cfg.scope_order())
    atomic_write(cpath, text)
    print(f"Demo only: nobody is here to read the list, so {ticked} lines are ticked for you, chosen by hand.")
    print()
    print(f"== {cpath} (excerpt) ==")
    lines = text.splitlines()
    print("\n".join(lines[:14]))
    print("...")
    print("\n".join(_demo_excerpt(lines)))
    print("...")
    print()
    rep = build(items, cfg, out, out / "skills", today=today())
    print(f"== tonebank build: wrote {len(rep.written)} files ==")
    for w in rep.written:
        print(f"  {w}")
    print()
    first = out / "skills" / rep.skills[0] / "SKILL.md"
    print(f"== {first} ==")
    print(first.read_text(encoding="utf-8").rstrip())
    print()
    zpath = out / "zips" / f"{rep.skills[0]}.zip"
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
