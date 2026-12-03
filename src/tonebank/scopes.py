"""Suggest scopes (one per business or brand) from names that recur across conversations, and write them to
tonebank.toml. Nothing here guesses beyond capitalised names: the user reads the suggestion before using it.

How a name is judged (all of it a heuristic, listed under Limits in the README):

- It is a capitalised word or run of up to three, found in the text of the chats and in their titles.
- Evidence for an organisation: "the X team" / "X crew", "Sam at X", "X Ltd", a last word such as Studio or
  Bakery, being in the titles of two or more chats.
- Evidence for a person: it follows a greeting or title, is the name after the comma of a closing line ("Send it,
  Marcus"), stands alone on a line, or is a common first name (wordlists.FIRST_NAMES). Organisation evidence wins.
- Not suggested: common first names, well-known places, the first word of a closing line ("Roll well, ..."), calendar
  and sentence words, apps and websites, and any word that is mostly written in lower case elsewhere in your chats.
- The shortest form that covers a longer one is kept ("Marlow" for "Marlow Kayak Tours"), and names that turn
  up in the same chats are one business ("Zephyra" with its product "Zingo").
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .classify import keyword_hits
from .config import Config, slug
from .errors import UserError
from .models import Conversation
from .stamp import atomic_write
from .wordlists import BUSINESS_NOUNS, CLOSINGS, COMMON_CAPS, FIRST_NAMES, PLACES, PRODUCTS

# a capitalised word or run of them ("Saffron & Sage", "Acme Pottery")
_NAME = re.compile(r"\b[A-Z][a-z][A-Za-z'’-]{1,}(?:[ ]+(?:&[ ]+)?[A-Z][a-z][A-Za-z'’-]{1,}){0,2}\b")
_PERSON_BEFORE = re.compile(
    r"(?:\b(?:hi|hello|hey|dear|dr|mr|mrs|ms|mx|miss|from|thanks|thank you|cheers|regards|love|with love)[,:]?[ ]+|"
    r"^\s*[-–—@]\s*)$",
    re.I,
)
_SENTENCE_START = re.compile(r"(?:^|[.!?:]\s*|[\"'(“]\s*)$")
# "Roll well, ..." / "Mossy regards, ...": a closing line whose first word is capitalised
_LEAD = re.compile(r"^\s*[A-Z]\w+(?:\s+[a-z]+){1,3},")
# "Send it, Sam": the name after the comma of a short closing line
_AFTER_CLOSING = re.compile(r"^\s*[A-Z][\w'’-]*(?:\s+[A-Za-z'’-]+){0,4},\s*$")
_ORG_SUFFIX = re.compile(r"^\s+(?:team|crew|gang|staff|squad|family|folks|people|HQ)\b", re.I)
_LEAD_WORDS = frozenset(
    ["from", "the", "at", "with", "for", "to", "hi", "hello", "dear", "thanks", "greetings", "cheers", "by"]
)
_CLOSING_LEAD = re.compile(r"^\s+[a-z]+(?:\s+[a-z]+){0,2}(?:,|\s+comma\b)")
_AFTER_COMMA = re.compile(r"[A-Z][\w'’-]*(?:\s+[A-Za-z'’-]+){0,4},\s*$")
_CONTRACTION = re.compile(r"n['’]t$|['’](?:s|re|ve|ll|d|m)$", re.I)
_TOKEN = re.compile(r"[A-Za-z][A-Za-z'’-]+")
MAX_SHARE = 0.6  # a name in more than this share of the chats is the user's own name or a common word
SHARED_CHATS = 0.5  # names that turn up in at least this share of the smaller name's chats are one business


@dataclass
class ScopeSuggestion:
    name: str
    keywords: list[str]
    conversations: int
    proper_noun: bool = False  # a keyword is also an ordinary word in these chats: match it as a name only


@dataclass
class _Stats:
    chats: set[int]
    total: int = 0
    person: int = 0
    org: int = 0
    lead: int = 0
    titles: int = 0
    body: int = 0
    body_chats: set[int] | None = None


def _scan(
    convs: list[Conversation],
) -> tuple[dict[str, _Stats], Counter[str], Counter[str]]:
    """Every candidate name with where and how it appears, plus counts of how each word is cased elsewhere."""
    stats: dict[str, _Stats] = {}
    lower: Counter[str] = Counter()
    cap_mid: Counter[str] = Counter()
    for i, c in enumerate(convs):
        parts = [(c.title, True), *[(t.text, False) for t in c.turns]]
        for text, is_title in parts:
            for tok in _TOKEN.findall(text):
                if tok.islower():
                    lower[tok] += 1
            for line in text.split("\n"):
                for m in _NAME.finditer(line):
                    words = m.group(0).split()
                    while words and (words[0].lower() in COMMON_CAPS or words[0].lower() in _LEAD_WORDS):
                        words = words[1:]
                    if not words:
                        continue
                    name = " ".join(words)
                    start = m.end() - len(m.group(0)) + m.group(0).index(words[0])
                    before = line[max(0, start - 16) : start]
                    mid = bool(before.strip()) and not _SENTENCE_START.search(before[-3:])
                    if mid and not is_title:
                        for w in words:
                            cap_mid[w.lower()] += 1
                    if len(words) == 1 and not is_title and not mid and not _AFTER_CLOSING.match(line[:start] + "x"):
                        continue  # a lone capitalised word at the start of a sentence is just a sentence
                    st = stats.setdefault(name, _Stats(set()))
                    st.chats.add(i)
                    st.total += 1
                    if is_title:
                        st.titles += 1
                    else:
                        st.body += 1
                        if st.body_chats is None:
                            st.body_chats = set()
                        st.body_chats.add(i)
                    after = line[m.end() :]
                    prefix = line[:start]
                    if _CLOSING_LEAD.match(after) and not before.rstrip().endswith(("the", "at", "@")):
                        st.lead += 1
                    elif _PERSON_BEFORE.search(before) or (
                        len(words) <= 2
                        and (
                            (_AFTER_COMMA.search(prefix) and len(line.split()) <= 12)
                            or (not after.strip() and not prefix.strip())
                        )
                    ):
                        st.person += 1
                    if (
                        _ORG_AFTER(after)
                        or re.search(r"(?:\bthe|\bat|@)\s*$", before, re.I)
                        and (_ORG_SUFFIX.match(after) or _AFTER_CLOSING.match(prefix.rsplit(" at", 1)[0] + ","))
                        or words[-1].lower() in BUSINESS_NOUNS
                    ):
                        st.org += 1
    return stats, lower, cap_mid


def _ORG_AFTER(after: str) -> bool:  # noqa: N802
    return bool(_ORG_SUFFIX.match(after))


def _is_listed(words: list[str]) -> bool:
    """Every word is a common first name, a well-known place, or a calendar/closing/app word."""
    return all(
        w.lower() in FIRST_NAMES or w.lower() in PLACES or w.lower() in PRODUCTS or w.lower() in CLOSINGS for w in words
    )


def _coverage(texts: list[str], form: str) -> set[int]:
    low = form.lower()
    pat = re.compile(r"(?<!\w)" + re.escape(low) + r"(?!\w)")
    return {i for i, t in enumerate(texts) if low in t and pat.search(t)}


def _owned_by(product: str, company: str, texts: list[str]) -> bool:
    """True if some chat or title says "<product> by <company>", "<product> from <company>" or "<company>'s <product>"."""
    p, c = re.escape(product), re.escape(company)
    pat = re.compile(rf"(?<!\w){p}\s+(?:by|from|at|\()\s*(?:the\s+)?{c}(?!\w)|(?<!\w){c}(?:['’]s|['’])\s+{p}(?!\w)")
    return any(pat.search(t) for t in texts)


def _is_common_word(keyword: str, texts: list[str]) -> bool:
    """True if the keyword also appears in these chats in a form other than the capitalised name ("kettle")."""
    pat = re.compile(r"(?<!\w)" + re.escape(keyword) + r"(?!\w)", re.I)
    return any(m.group(0) != keyword for t in texts for m in pat.finditer(t))


def suggest_scopes(convs: list[Conversation], cfg: Config | None = None, limit: int = 8) -> list[ScopeSuggestion]:
    """Names that recur in several chats, grouped when they turn up in the same chats."""
    n = len(convs)
    if n < 4:
        return []
    stats, lower, cap_mid = _scan(convs)
    texts = [(c.title + "\n" + "\n".join(t.text for t in c.turns)).lower() for c in convs]
    title_floor = 2

    def common_word(w: str) -> bool:
        lw = w.lower()
        return lower[lw] >= 3 and lower[lw] >= 2 * cap_mid[lw]

    floor = max(3, round(n * 0.05))
    kept: dict[str, set[int]] = {}
    for name, st in stats.items():
        words = name.split()
        if (
            _is_listed(words)
            or st.lead * 2 >= max(st.body, 1)
            or _CONTRACTION.search(name)
            or (len(words) == 1 and common_word(words[0]))
        ):
            continue
        if len(words) == 1 and words[0].lower() in BUSINESS_NOUNS:
            continue
        if (
            len(words) == 1
            and st.body == 0
            or st.org == 0
            and st.titles < 2
            and len(words) == 1
            and len(st.body_chats or ()) < floor
        ):
            continue  # only ever seen in titles or rarely: could be any capitalised word
        if st.org == 0 and (st.person * 4 >= st.total or (len(words) == 1 and words[0].lower() in FIRST_NAMES)):
            continue  # a person
        if (
            st.org == 0
            and len(words) == 2
            and words[0].lower() in FIRST_NAMES
            and words[1].lower() not in BUSINESS_NOUNS
        ):
            continue  # a person's full name
        if all(common_word(w) for w in words):
            continue
        cover = _coverage(texts, name) | st.chats
        if len(cover) < (title_floor if st.titles >= 2 else floor) or len(cover) > n * MAX_SHARE:
            continue
        kept[name] = cover

    # the shortest leading part of a name that covers it ("Marlow" for "Marlow Kayak Tours")
    chosen: dict[str, set[int]] = {}
    for name, cover in sorted(kept.items(), key=lambda kv: (len(kv[0].split()), kv[0])):
        words = name.split()
        form, fc = name, cover
        for k in range(1, len(words)):
            head = " ".join(words[:k])
            if (
                head not in stats
                or _is_listed(words[:k])
                or all(common_word(w) for w in words[:k])
                or words[k - 1] == "&"
            ):
                continue
            hc = _coverage(texts, head)
            if len(hc) <= max(len(cover) + 2, len(cover) * 1.25) and len(hc) <= n * MAX_SHARE:
                form, fc = head, hc | cover
                break
        if form in chosen:
            chosen[form] |= fc
        else:
            chosen[form] = set(fc)

    # names in (nearly) the same chats are one business: a product beside its company, or a name that sits next to
    # another in the text ("Pocketroster by Orrin Labs", "Orrin's Pocketroster")
    raw = [c.title + "\n" + "\n".join(t.text for t in c.turns) for c in convs]
    company: dict[str, str] = {}  # product -> the company it is said to belong to
    links: set[frozenset[str]] = set()
    for a in chosen:
        for b in chosen:
            if a != b and _owned_by(a, b, raw):
                links.add(frozenset((a, b)))
                company.setdefault(a, b)
    forms = sorted(chosen, key=lambda k: (-len(chosen[k]), len(k.split()), k))
    groups: list[tuple[set[int], list[str]]] = []
    for form in forms:
        ks = chosen[form]
        for gs, names in groups:
            small, big = sorted((ks, gs), key=len)
            if (
                len(ks & gs) / max(len(small), 1) >= SHARED_CHATS
                or any(frozenset((form, o)) in links for o in names)
                or any(
                    o.lower().startswith(form.lower() + " ") or form.lower().startswith(o.lower() + " ") for o in names
                )
            ):
                gs |= ks
                names.append(form)
                break
        else:
            groups.append((set(ks), [form]))
    for _, names in groups:  # the company names the business, its product is an alias
        owner = next((company[n] for n in names if n in company and company[n] in names), None)
        if owner:
            names.remove(owner)
            names.insert(0, owner)

    taken = set(cfg.scopes) if cfg else set()
    known = {kw.lower() for kws in (cfg.scopes.values() if cfg else []) for kw in kws}
    out: list[ScopeSuggestion] = []
    for _gs, names in sorted(groups, key=lambda g: (-len(g[0]), g[1][0])):
        if any(nm.lower() in known for nm in names):
            continue
        base = names[0]
        words = base.replace("&", " ").split()
        while len(words) > 1 and words[-1].lower() in BUSINESS_NOUNS:
            words.pop()
        name = slug(" ".join(words))
        if name in taken:
            continue
        taken.add(name)
        kws = _shortest(names)
        proper = any(_is_common_word(k, raw) for k in kws)
        mentions = sum(
            1 for c, t in zip(convs, raw, strict=True) if any(keyword_hits(k, t, c.title, proper) for k in kws)
        )
        out.append(ScopeSuggestion(name, kws, max(mentions, 1), proper))
        if len(out) >= limit:
            break
    return out


def _shortest(names: list[str]) -> list[str]:
    """Drop forms that only extend another form of the same business, and bare business nouns."""
    keep: list[str] = []
    for nm in sorted(names, key=lambda x: (len(x), x)):
        low = nm.lower()
        if len(nm.split()) == 1 and low in BUSINESS_NOUNS:
            continue
        if any(re.search(r"(?<!\w)" + re.escape(k.lower()) + r"(?!\w)", low) for k in keep):
            continue
        keep.append(nm)
    return keep or names[:1]


def describe(found: list[ScopeSuggestion], total: int) -> str:
    names = ", ".join(f"{s.keywords[0]} ({s.conversations} chats)" for s in found)
    return f"Found {len(found)} likely business{'es' if len(found) != 1 else ''} in {total} chats: {names}."


def toml_block(found: list[ScopeSuggestion]) -> str:
    lines: list[str] = []
    for s in found:
        kws = ", ".join('"' + k.replace("\\", "\\\\").replace('"', '\\"') + '"' for k in s.keywords)
        lines += [f"[scopes.{s.name}]", f"keywords = [{kws}]"]
        if s.proper_noun:
            lines.append("proper_noun = true  # also an ordinary word in your chats: only match it used as a name")
        lines.append("")
    return "\n".join(lines)


def write_scopes(path: Path, found: list[ScopeSuggestion]) -> int:
    """Append the suggested scopes to `path` (created if missing). Existing scopes and settings are untouched."""
    if not found:
        raise UserError("no likely businesses found, so nothing to write (add [scopes.<name>] by hand)")
    block = toml_block(found)
    old = path.read_text(encoding="utf-8") if path.is_file() else ""
    sep = "" if not old or old.endswith("\n\n") else ("\n" if old.endswith("\n") else "\n\n")
    atomic_write(path, old + sep + block)
    return len(found)
