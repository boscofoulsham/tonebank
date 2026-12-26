"""tonebank build: ticked lines in candidates.md -> SKILL.md files, STYLE.md and a changelog.

Only ticked lines are built, in the words of the line (yours, or the reworded text the reader wrote in it). tonebank
does not decide between lines and does not compare them: that is the reader's job (`tonebank guide`).
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import json
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from . import __version__
from .candidates import Item
from .classify import TASKS
from .config import UNSCOPED, Config, slug
from .errors import UserError
from .redact import compile_names, redact
from .skillcheck import validate_skill
from .stamp import PLACEHOLDER, after_stamp, atomic_write, is_unedited, stamp

STATE_FILE = ".tonebank-state.json"
CHANGELOG = "BUILD-CHANGELOG.md"
CHANGELOG_HEAD = "# tonebank build changelog\n\n" + PLACEHOLDER + "\n"
ZIP_DIR = "zips"
MAX_DESCRIPTION = 200  # the Agent Skills limit is 1024; one claude.ai help article says 200, so stay under both

TASK_LABEL = {
    "email": "Email",
    "social": "Social post",
    "code": "Code and commit",
    "docs": "Document",
    "general": "General writing",
}
TASK_USE = {
    "email": "drafting, rewriting or replying to emails",
    "social": "writing or editing social media posts and captions",
    "code": "writing code comments, commit messages, pull request text and technical replies",
    "docs": "writing or editing documents, reports, READMEs and other long-form text",
    "general": "writing or editing any text",
}


@dataclass
class Rule:
    text: str
    times: int = 1  # how many times the line says it was written


@dataclass
class SkillPlan:
    name: str
    scope: str
    task: str  # "" for a per-scope skill with one section per task type
    sections: list[tuple[str, list[Rule]]]
    path: Path

    @property
    def rules(self) -> list[Rule]:
        return [r for _, rs in self.sections for r in rs]


@dataclass
class BuildReport:
    written: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    retired: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)  # files that would be overwritten
    changes: list[str] = field(default_factory=list)  # changelog lines
    skills: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    unplaced: list[str] = field(default_factory=list)  # ticked lines of candidates.md that no skill could take
    contents: dict[str, str] = field(default_factory=dict)  # the text of each text file that would be written
    dry_run: bool = False

    @property
    def would_change(self) -> bool:
        return bool(self.written or self.removed or self.retired)


def skill_name(scope: str, task: str) -> str:
    tail = f"-{slug(task, 20)}-style"
    return f"{slug(scope, 64 - len(tail))}{tail}"


def _sentence(text: str) -> str:
    t = " ".join(text.split())
    if not t:
        return t
    t = t[0].upper() + t[1:]
    return t if t[-1] in ".!?\"'\u201d\u2019)" else t + "."


def _same(text: str) -> str:
    """What two ticked lines must share to be one rule: the same text as it is built, white space and a capital first
    letter and a closing full stop aside. "Use - not -." and "Use & not +." are different rules."""
    return _sentence(text)


def collect_rules(items: list[Item], notes: list[str] | None = None) -> dict[tuple[str, str], list[Rule]]:
    """Ticked items per (scope, writing), in the order of the file. A ticked line is never dropped, except one whose
    text is exactly the same as another ticked line's (then it is built once, and `notes` says how many)."""
    out: dict[tuple[str, str], list[Rule]] = {}
    seen: dict[tuple[str, str], dict[str, Rule]] = {}
    dropped: list[str] = []
    for it in items:
        if not (it.checked and it.text.strip()):
            continue
        key = (it.scope, _clean(it.writing) or "general")
        k = _same(it.text)
        if k in seen.setdefault(key, {}):
            seen[key][k].times += it.times
            dropped.append(k)
            continue
        rule = Rule(k, it.times)
        seen[key][k] = rule
        out.setdefault(key, []).append(rule)
    # an identical rule ticked for general writing and for one kind of writing is built once, in the widest section
    for (scope, task), rules in out.items():
        if task == "general":
            continue
        wide = {r.text for r in out.get((scope, "general"), [])}
        dropped += [r.text for r in rules if r.text in wide]
        rules[:] = [r for r in rules if r.text not in wide]
    if dropped and notes is not None:
        notes.append(
            f"{len(dropped)} ticked line(s) had the same text as another ticked line (white space, a first capital and a "
            "closing full stop aside) and are built once "
            f"(for example: {dropped[0]})"
        )
    return {k: v for k, v in out.items() if v}


def _clean(t: str) -> str:
    return " ".join(t.replace("<", "").replace(">", "").split())


TASK_NOUN = {
    "email": "emails",
    "social": "social posts",
    "code": "commit messages and code comments",
    "docs": "documents",
}


def description_for(scope: str, task: str, cfg: Config, tasks: list[str] | None = None) -> str:
    """What the skill does and when to use it, in at most MAX_DESCRIPTION characters.

    `task` names a single-task skill (--split-by-task); `tasks` lists the task types a per-scope skill
    covers. Scope keywords help Claude notice the right skill, but they are published in the description,
    so a keyword that redaction would change (a listed name, an email, ...) is left out.
    """
    default = scope == cfg.default_scope
    if scope == UNSCOPED and cfg.scopes:
        what = "Style rules learned from the user's own corrections in chats that matched none of their businesses."
        return _clean(f"{what} Use only when none of the businesses applies.")[:MAX_DESCRIPTION]
    scope_c = _clean(redact(scope, cfg.redact_names))
    if tasks is None:
        label = TASK_LABEL.get(task, task.capitalize())
        use = TASK_USE.get(task, f"writing {task} content")
        if default:
            d = f"{label} style rules learned from the user's own corrections. Use when {use}, for any business or topic."
            return _clean(d)[:MAX_DESCRIPTION]
        head = (
            f"{label} style rules for {scope_c}, learned from the user's own corrections. Use when {use} for {scope_c}"
        )
    else:
        nouns = [TASK_NOUN[t] for t in tasks if t in TASK_NOUN]
        uses = (", ".join(nouns[:-1]) + " or " + nouns[-1] if len(nouns) > 1 else nouns[0]) if nouns else ""
        if not uses:
            uses = "any text"
        elif "general" in tasks:
            uses = f"{uses} or other text"
        if default:
            d = f"Style rules learned from the user's own corrections. Use when writing {uses}, for any business or topic."
            return _clean(d)[:MAX_DESCRIPTION]
        head = (
            f"Style rules for {scope_c}, learned from the user's own corrections. Use when writing {uses} for {scope_c}"
        )
    kws = [k for k in map(_clean, cfg.scopes.get(scope, [])) if k and redact(k, cfg.redact_names) == k]
    chosen: list[str] = []
    for k in kws:
        if len(head) + len(" (mentions: " + ", ".join([*chosen, k]) + ").") <= MAX_DESCRIPTION:
            chosen.append(k)
    d = head + (f" (mentions: {', '.join(chosen)})." if chosen else ".")
    d = _clean(d)
    if len(d) > MAX_DESCRIPTION:
        d = d[: MAX_DESCRIPTION - 3].rsplit(" ", 1)[0] + "..."
    return d


def _section_title(task: str, first: bool, single: bool) -> str:
    """A rule that came from one kind of writing stays under that heading, even when it is the only section."""
    if task == "general":
        return "Rules" if single or first else "General rules"
    return f"{TASK_LABEL.get(task, task.capitalize())} rules"


def render_skill(plan: SkillPlan, cfg: Config) -> str:
    per_scope = plan.task == ""
    desc = (
        description_for(plan.scope, "", cfg, [t for t, _ in plan.sections])
        if per_scope
        else description_for(plan.scope, plan.task, cfg)
    )
    title = f"Style: {plan.scope}" if per_scope else f"{TASK_LABEL.get(plan.task, plan.task)} style: {plan.scope}"
    lines = [
        "---",
        f"name: {plan.name}",
        f"description: {json.dumps(desc, ensure_ascii=False)}",
        "---",
        PLACEHOLDER.rstrip("\n"),
        "",
        f"# {title}",
        "",
        "These rules are the user's own instructions, picked out of what they wrote in their chats. Apply every rule in every draft, "
        "without announcing that you are doing so."
        + (
            " A section named after a kind of writing applies only to that kind of writing."
            if len(plan.sections) > 1
            else ""
        ),
    ]
    for n, (task, rules) in enumerate(plan.sections):
        lines += ["", f"## {_section_title(task, n == 0, len(plan.sections) == 1)}", ""]
        lines += [f"{i}. {r.text}" for i, r in enumerate(rules, 1)]
    note = (
        f"Built by tonebank {__version__} from {len(plan.rules)} ticked line{'s' if len(plan.rules) != 1 else ''} of "
        "candidates.md. Each rule is the user's own wording of a sentence they wrote in a chat, or a rewording the "
        "reader of the list put in the ticked line."
    )
    lines += ["", "## Source note", "", note]
    return stamp("\n".join(lines) + "\n")


def render_style(plans: list[SkillPlan]) -> str:
    lines = [
        PLACEHOLDER.rstrip("\n"),
        "# Style rules",
        "",
        "Paste this into your Project instructions (claude.ai) or CLAUDE.md. Rebuild with `tonebank build`.",
        "",
    ]
    for scope in dict.fromkeys(p.scope for p in plans):
        lines += [f"## {scope}", ""]
        for p in (p for p in plans if p.scope == scope):
            for task, rules in p.sections:
                lines += [f"### {TASK_LABEL.get(task, task)}", ""]
                lines += [f"{i}. {r.text}" for i, r in enumerate(rules, 1)]
                lines.append("")
    return stamp("\n".join(lines).rstrip() + "\n")


def render_zip(name: str, skill_md: str) -> bytes:
    """A claude.ai-uploadable archive: the skill folder is the top level, SKILL.md inside it.

    Layout per https://claude.com/docs/skills/how-to.md ("Package your skill"). Fixed timestamps and
    no compression make the bytes identical from run to run.
    """
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zf:
        info = zipfile.ZipInfo(f"{name}/SKILL.md", date_time=(2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_STORED
        info.external_attr = 0o644 << 16
        zf.writestr(info, skill_md.encode("utf-8"))
    return buf.getvalue()


def zip_is_ours_and_unedited(path: Path) -> bool:
    try:
        with zipfile.ZipFile(path) as zf:
            names = zf.namelist()  # exactly the one entry we write; anything added means the user changed it
            return len(names) == 1 and names[0].endswith("/SKILL.md") and is_unedited(zf.read(names[0]).decode("utf-8"))
    except (zipfile.BadZipFile, OSError, UnicodeDecodeError, KeyError):
        return False


def scope_skill_name(scope: str) -> str:
    return f"{slug(scope, 58)}-style"


def guard_listed_names(items: list[Item], cfg: Config, notes: list[str] | None = None) -> list[Item]:
    """The names in `redact_names` never reach a skill, whatever got into candidates.md by hand or by a reworded line:
    a scope whose name holds one is refused (it would become a heading, a folder and a zip name), and in a ticked line
    each listed name is replaced by `[name]` (the line is kept). Only listed names are touched here; the rest of the
    redaction is a net for harvest, not for the words you or your reader wrote."""
    pat = compile_names(cfg.redact_names)
    if pat is None:
        return items
    for sc in dict.fromkeys([*cfg.scopes, *(i.scope for i in items)]):
        if pat.sub("[name]", sc) != sc:
            raise UserError(
                "a scope name holds a name from redact_names, so it cannot be a heading, a folder or a zip name: "
                "rename that scope in tonebank.toml and in candidates.md"
            )
    if any(i.checked and pat.sub("[name]", i.writing) != i.writing for i in items):
        raise UserError(
            "a `writing:` line under a ticked line holds a name from redact_names; it would become a heading, and a "
            "folder and zip name with --split-by-task: change that line in candidates.md"
        )
    out: list[Item] = []
    changed = 0
    for it in items:
        if it.checked and pat.sub("[name]", it.text) != it.text:
            it = dataclasses.replace(it, text=pat.sub("[name]", it.text))
            changed += 1
        out.append(it)
    if changed and notes is not None:
        notes.append(
            f"{changed} ticked line(s) held a name from redact_names; each was replaced by [name] in the skill "
            "(the line is kept: reword it in candidates.md if it reads badly)"
        )
    return out


def plan_build(
    items: list[Item],
    cfg: Config,
    skills_dir: Path,
    polish: Callable[[str, list[str]], list[str]] | None = None,
    split_by_task: bool = False,
    notes: list[str] | None = None,
) -> list[SkillPlan]:
    items = guard_listed_names(items, cfg, notes)
    groups = {k: v for k, v in collect_rules(items, notes).items() if v}
    order = cfg.scope_order()

    def scope_key(scope: str) -> tuple[int, str]:
        return (order.index(scope) if scope in order else len(order), scope)

    plans: list[SkillPlan] = []
    names: dict[str, tuple[str, str]] = {}

    def add(name: str, scope: str, task: str, sections: list[tuple[str, list[Rule]]]) -> None:
        if name in names:
            raise UserError(
                f"scopes/tasks {names[name]} and {(scope, task)} both become the skill name '{name}'; rename one"
            )
        names[name] = (scope, task)
        plan = SkillPlan(name, scope, task, sections, skills_dir / name / "SKILL.md")
        if polish:
            free = list(plan.rules)
            new = polish(name, [r.text for r in free])
            for r, t in zip(free, new, strict=False):
                r.text = _sentence(t)
        plans.append(plan)

    if split_by_task:
        for (scope, task), rules in sorted(groups.items(), key=lambda kv: (scope_key(kv[0][0]), kv[0][1])):
            add(skill_name(scope, task), scope, task, [(task, rules)])
        return plans
    by_scope: dict[str, dict[str, list[Rule]]] = {}
    for (scope, task), rules in groups.items():
        by_scope.setdefault(scope, {})[task] = rules
    for scope in sorted(by_scope, key=scope_key):
        tasks = by_scope[scope]
        sections: dict[str, list[Rule]] = dict(tasks)
        ordered = [(t, sections[t]) for t in dict.fromkeys(["general", *TASKS]) if sections.get(t)]
        ordered += [(t, rs) for t, rs in sections.items() if t not in {x for x, _ in ordered} and rs]
        add(scope_skill_name(scope), scope, "", ordered)
    return plans


def load_state(out_dir: Path) -> dict:
    p = out_dir / STATE_FILE
    if not p.is_file():
        return {"build": 0, "skills": {}}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError
    except (ValueError, OSError):
        raise UserError(f"{p} is damaged; delete it to start a fresh build history") from None
    data.setdefault("build", 0)
    data.setdefault("skills", {})
    return data


def _diff_lines(old_skills: dict, plans: list[SkillPlan]) -> list[str]:
    lines: list[str] = []
    now = {p.name: p for p in plans}
    for name, p in now.items():
        new_rules = [r.text for r in p.rules]
        if name not in old_skills:
            lines.append(f"- new skill {name} ({len(new_rules)} rule{'s' if len(new_rules) != 1 else ''})")
            lines += [f"  - added: {r}" for r in new_rules]
            continue
        old_rules = old_skills[name].get("rules", [])
        added = [r for r in new_rules if r not in old_rules]
        gone = [r for r in old_rules if r not in new_rules]
        if added or gone:
            lines.append(f"- {name}: +{len(added)} / -{len(gone)} rules")
            lines += [f"  - added: {r}" for r in added]
            lines += [f"  - removed: {r}" for r in gone]
    for name in old_skills:
        if name not in now:
            lines.append(f"- retired skill {name}")
    return lines


def _read(path: Path) -> str | bytes:
    return path.read_bytes() if path.suffix == ".zip" else path.read_text(encoding="utf-8")


def _may_overwrite(path: Path) -> bool:
    """A file is ours to regenerate only if it carries a stamp that still verifies (or is a zip of one)."""
    if path.suffix == ".zip":
        return zip_is_ours_and_unedited(path)
    try:
        return is_unedited(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return False


def build(
    items: list[Item],
    cfg: Config,
    out_dir: Path,
    skills_dir: Path,
    *,
    force: bool = False,
    prune: bool = False,
    dry_run: bool = False,
    today: str = "",
    polish: Callable[[str, list[str]], list[str]] | None = None,
    zips: bool = True,
    split_by_task: bool = False,
    unplaced: list[str] | None = None,
) -> BuildReport:
    notes: list[str] = []
    plans = plan_build(items, cfg, skills_dir, polish, split_by_task, notes)
    report = BuildReport(dry_run=dry_run, skills=[p.name for p in plans], notes=notes)
    report.unplaced = list(unplaced or [])
    if not plans:
        if report.unplaced:
            return report  # nothing to write, and the caller says why and exits 1
        raise UserError("no accepted rules: tick at least one `- [x]` in candidates.md first")
    state = load_state(out_dir)
    old_skills: dict = state["skills"]

    desired: dict[Path, str | bytes] = {}
    for p in plans:
        text = render_skill(p, cfg)
        desired[p.path] = text
        if zips:
            desired[out_dir / ZIP_DIR / f"{p.name}.zip"] = render_zip(p.name, text)
    desired[out_dir / "STYLE.md"] = render_style(plans)

    # changelog entry (only when the set of rules changed)
    retired_names = [n for n in old_skills if n not in {p.name for p in plans}]
    changes = _diff_lines(old_skills, plans)
    report.changes = changes
    if changes:
        cl_path = out_dir / CHANGELOG
        entry = f"## Build {int(state['build']) + 1} - {today}\n\n" + "\n".join(changes) + "\n"
        if notes:
            entry += "\nNotes on ticked rules:\n\n" + "\n".join(f"- {n}" for n in notes) + "\n"
        prev = ""
        if cl_path.is_file():
            try:
                prev = after_stamp(cl_path.read_text(encoding="utf-8")).lstrip("\n")
            except (OSError, UnicodeDecodeError):
                prev = ""  # unreadable: the conflict check below will refuse to overwrite it
        desired[cl_path] = stamp(CHANGELOG_HEAD + entry + ("\n" + prev if prev.strip() else ""))

    # conflicts: never overwrite a file that is not ours, or that you have edited since we wrote it
    for path, content in desired.items():
        if path.is_file() and _read(path) != content and not _may_overwrite(path) and not force:
            report.conflicts.append(str(path))
    if report.conflicts:
        return report  # caller prints and exits non-zero; nothing has been written

    for path, content in desired.items():
        if path.is_file() and _read(path) == content:
            report.unchanged.append(str(path))
            continue
        report.written.append(str(path))
        if isinstance(content, str):
            report.contents[str(path)] = content
        if not dry_run:
            atomic_write(path, content)
            if path.name == "SKILL.md":
                problems = validate_skill(path)
                if problems:  # a bug in tonebank, not a user error
                    raise RuntimeError(f"generated invalid skill {path}: {'; '.join(problems)}")

    # retired skills: only delete files we wrote and you have not touched, and only with --prune
    retired_state: dict = dict(state.get("retired", {}))
    for name in retired_names:
        retired_state[name] = {"path": old_skills[name].get("path", "")}
    retired_state = {n: v for n, v in retired_state.items() if n not in {p.name for p in plans}}
    for name, info in list(retired_state.items()):
        p = Path(info.get("path", ""))
        if not p.is_file() or skills_dir not in p.parents:
            retired_state.pop(name, None)
            continue
        if prune and _may_overwrite(p):
            victims = [p]
            z = out_dir / ZIP_DIR / f"{name}.zip"
            if z.is_file() and zip_is_ours_and_unedited(z):
                victims.append(z)
            report.removed += [str(v) for v in victims]
            if not dry_run:
                for v in victims:
                    v.unlink()
                with contextlib.suppress(OSError):
                    p.parent.rmdir()
                retired_state.pop(name, None)
        else:
            report.retired.append(str(p))

    if not dry_run and (report.written or report.removed or retired_state != state.get("retired", {})):
        new_state = {
            "build": int(state["build"]) + (1 if changes else 0),
            "retired": retired_state,
            "skills": {
                p.name: {"scope": p.scope, "task": p.task, "rules": [r.text for r in p.rules], "path": str(p.path)}
                for p in plans
            },
        }
        atomic_write(out_dir / STATE_FILE, json.dumps(new_state, indent=2, sort_keys=True) + "\n")
    return report
