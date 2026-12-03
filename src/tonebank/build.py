"""tonebank build: accepted rules in candidates.md -> SKILL.md files, STYLE.md and a changelog."""

from __future__ import annotations

import contextlib
import io
import json
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from . import __version__
from .candidates import Item
from .cluster import canon_tokens, distinguishers, jaccard
from .config import Config, slug
from .errors import UserError
from .redact import redact
from .skillcheck import validate_skill
from .stamp import PLACEHOLDER, after_stamp, atomic_write, is_unedited, stamp

STATE_FILE = ".tonebank-state.json"
CHANGELOG = "BUILD-CHANGELOG.md"
CHANGELOG_HEAD = "# tonebank build changelog\n\n" + PLACEHOLDER + "\n"
ZIP_DIR = "zips"
MAX_EXAMPLES = 4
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
    seen: int | None
    examples: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class SkillPlan:
    name: str
    scope: str
    task: str
    rules: list[Rule]
    path: Path


@dataclass
class BuildReport:
    written: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    retired: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)
    changes: list[str] = field(default_factory=list)  # changelog lines
    skills: list[str] = field(default_factory=list)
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
    return t if t[-1] in ".!?\"'”’)" else t + "."


def collect_rules(
    items: list[Item], similarity: float, private_words: list[str] | None = None
) -> dict[tuple[str, str], list[Rule]]:
    """Ticked items per (scope, task): ranked by recurrence, near-duplicates merged."""
    groups: dict[tuple[str, str], list[tuple[int, Item]]] = {}
    for n, it in enumerate(items):
        if it.checked and it.text.strip():
            groups.setdefault((it.scope, it.task), []).append((n, it))
    out: dict[tuple[str, str], list[Rule]] = {}
    for key, members in groups.items():
        members.sort(key=lambda p: (-(p[1].seen or 0), p[0]))
        rules: list[Rule] = []
        toks: list[frozenset[str]] = []
        sigs: list[frozenset[str]] = []
        for _, it in members:
            t = canon_tokens(it.text)
            sig = distinguishers(it.text)
            dup = next(
                (i for i, o in enumerate(toks) if jaccard(t, o) >= similarity and sigs[i] == sig),
                None,
            )
            ex = [(p.before, p.after) for p in it.examples]
            if it.promoted and private_words:
                # a rule shared by several businesses must not show one business's names or sign-offs
                ex = [e for e in ex if not any(w.lower() in (e[0] + " " + e[1]).lower() for w in private_words)]
            if dup is not None:
                rules[dup].examples += ex
                continue
            toks.append(t)
            sigs.append(sig)
            rules.append(Rule(_sentence(it.text), it.seen, ex))
        out[key] = rules
    return out


def _clean(t: str) -> str:
    return " ".join(t.replace("<", "").replace(">", "").split())


def description_for(scope: str, task: str, cfg: Config) -> str:
    """What the skill does and when to use it, in at most MAX_DESCRIPTION characters.

    Scope keywords help Claude notice the right skill, but they are published in the description, so a
    keyword that redaction would change (a listed name, an email, ...) is left out.
    """
    label = TASK_LABEL.get(task, task.capitalize())
    use = TASK_USE.get(task, f"writing {task} content")
    if scope == cfg.default_scope:
        d = f"{label} style rules learned from the user's own corrections. Use when {use}, for any business or topic."
        return _clean(d)[:MAX_DESCRIPTION]
    scope_c = _clean(redact(scope, cfg.redact_names))
    head = f"{label} style rules for {scope_c}, learned from the user's own corrections. Use when {use} for {scope_c}"
    kws = [k for k in map(_clean, cfg.scopes.get(scope, [])) if k and redact(k, cfg.redact_names) == k]
    chosen: list[str] = []
    for k in kws:
        if len(head) + len(" (mentions: " + ", ".join([*chosen, k]) + ").") <= MAX_DESCRIPTION:
            chosen.append(k)
    d = head + (f" (mentions: {', '.join(chosen)})." if chosen else ".")
    if len(d) > MAX_DESCRIPTION:
        d = d[: MAX_DESCRIPTION - 3].rsplit(" ", 1)[0] + "..."
    return d


def render_skill(plan: SkillPlan, cfg: Config, examples: bool = True) -> str:
    desc = description_for(plan.scope, plan.task, cfg)
    title = f"{TASK_LABEL.get(plan.task, plan.task)} style: {plan.scope}"
    lines = [
        "---",
        f"name: {plan.name}",
        f"description: {json.dumps(desc, ensure_ascii=False)}",
        "---",
        PLACEHOLDER.rstrip("\n"),
        "",
        f"# {title}",
        "",
        "These rules come from corrections the user made again and again. Apply every rule in every draft, "
        "without announcing that you are doing so.",
        "",
        "## Rules",
        "",
    ]
    lines += [f"{i}. {r.text}" for i, r in enumerate(plan.rules, 1)]
    shown = list(dict.fromkeys(e for r in plan.rules for e in r.examples))[:MAX_EXAMPLES] if examples else []
    if shown:
        lines += ["", "## Instead of / Write", ""]
        for before, after in shown:
            lines += [f"- Instead of: {before}", f"  Write: {after}"]
    seen = [str(r.seen) if r.seen is not None else "hand-written" for r in plan.rules]
    note = (
        f"Built by tonebank {__version__} from {len(plan.rules)} accepted rule{'s' if len(plan.rules) != 1 else ''}. "
        f"This note is counts only: conversations in which each rule was corrected, in rule order: {', '.join(seen)}."
    )
    if shown:
        note += (
            " The examples above are redacted excerpts from your own chats. Redaction is pattern-based and "
            "misses names you did not list, so read them before you share this skill."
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
            lines += [f"### {TASK_LABEL.get(p.task, p.task)}", ""]
            lines += [f"{i}. {r.text}" for i, r in enumerate(p.rules, 1)]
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


def plan_build(
    items: list[Item],
    cfg: Config,
    skills_dir: Path,
    polish: Callable[[str, list[str]], list[str]] | None = None,
) -> list[SkillPlan]:
    private = sorted({k for kws in cfg.scopes.values() for k in kws} | set(cfg.scopes))
    groups = collect_rules(items, cfg.similarity, private)
    order = cfg.scope_order()
    plans: list[SkillPlan] = []
    names: dict[str, tuple[str, str]] = {}
    for (scope, task), rules in sorted(
        groups.items(),
        key=lambda kv: (order.index(kv[0][0]) if kv[0][0] in order else len(order), kv[0]),
    ):
        name = skill_name(scope, task)
        if name in names:
            raise UserError(
                f"scopes/tasks {names[name]} and {(scope, task)} both become the skill name '{name}'; rename one"
            )
        names[name] = (scope, task)
        if polish:
            new = polish(name, [r.text for r in rules])
            for r, t in zip(rules, new, strict=False):
                r.text = _sentence(t)
        plans.append(SkillPlan(name, scope, task, rules, skills_dir / name / "SKILL.md"))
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
    examples: bool = True,
    zips: bool = True,
) -> BuildReport:
    plans = plan_build(items, cfg, skills_dir, polish)
    report = BuildReport(dry_run=dry_run, skills=[p.name for p in plans])
    if not plans:
        raise UserError("no accepted rules: tick at least one `- [x]` in candidates.md first")
    state = load_state(out_dir)
    old_skills: dict = state["skills"]

    desired: dict[Path, str | bytes] = {}
    for p in plans:
        text = render_skill(p, cfg, examples)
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
