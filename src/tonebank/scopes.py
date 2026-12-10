"""Suggest scopes (one per business or brand) from names that recur across conversations, and write them to
tonebank.toml. Nothing here guesses beyond capitalised names: the user reads the suggestion before using it.

How a name is judged (all of it a heuristic, listed under Limits in the README):

- It is a capitalised word or run of up to three, found in the text of the chats and in their titles.
- Evidence for an organisation: "the X team" / "X crew", "Sam at X", "X Ltd", a last word such as Studio or
  Bakery, being in the titles of two or more chats.
- Evidence for a person: it follows a greeting or title, is the name after the comma of a closing line ("Send it,
  Marcus"), stands alone on a line, or is a common first name (wordlists.FIRST_NAMES). Organisation evidence wins.
- Not suggested: common first names, well-known places, the first word of a closing line ("Bright days, ..."), calendar
  and sentence words, apps and websites, and any word that is mostly written in lower case elsewhere in your chats.
- The shortest form that covers a longer one is kept ("Acme" for "Acme Kayak Tours"), and names that turn
  up in the same chats are one business ("Zephyra" with its product "Zingo"): both in one message, or together in
  at least a quarter of the smaller name's chats.
- Names are read as Unicode words ("Železný", "Novák Bakery"); "Zelezny" and "Železný" are one name, written as aliases.
- `proper_noun` is suggested only when a name is an ordinary English word (wordlists.DICTIONARY): an invented name
  matches in any case.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from .classify import keyword_hits
from .config import Config, slug
from .errors import UserError
from .models import Conversation
from .stamp import atomic_write
from .textfold import ascii_letters
from .wordlists import BUSINESS_NOUNS, CLOSINGS, COMMON_CAPS, FIRST_NAMES, PLACES, PRODUCTS, is_dictionary_word

# a capitalised word or run of up to three ("Fox & Finch", "Acme Pottery", "Železný Ceramics"), any script with case
_WORD = re.compile(r"[^\W\d_](?:[^\W\d_]|['’-])+")
_GAP = re.compile(r"^[ ]+(?:&[ ]+)?$")
# a capitalised word that opens a rule ("Use British", "Keep it short"), never a business
_RULE_OPENERS = frozenset(
    [
        "use",
        "keep",
        "never",
        "always",
        "open",
        "sign",
        "start",
        "end",
        "avoid",
        "make",
        "no",
        "don't",
        "dont",
        "write",
        "say",
        "drop",
        "stop",
        "skip",
        "lose",
        "cut",
        "add",
        "ban",
        "replace",
        "change",
        "remove",
        "delete",
        "please",
        "try",
        "only",
        "max",
        "maximum",
        "under",
        "over",
        "give",
        "put",
        "turn",
        "call",
    ]
)


class _Run:
    """A run of capitalised words in a line, shaped like a regex match for the code that reads it."""

    def __init__(self, text: str, start: int) -> None:
        self._text, self._start = text, start

    def group(self, _n: int = 0) -> str:
        return self._text

    def end(self) -> int:
        return self._start + len(self._text)


def _is_cap(w: str) -> bool:
    return len(w) >= 3 and w[0].isupper() and w[1].islower()


def _name_runs(line: str) -> list[_Run]:
    toks = [m for m in _WORD.finditer(line) if _is_cap(m.group(0))]
    runs: list[_Run] = []
    i = 0
    while i < len(toks):
        j = i
        while j + 1 < len(toks) and j - i < 2 and _GAP.match(line[toks[j].end() : toks[j + 1].start()]):
            j += 1
        runs.append(_Run(line[toks[i].start() : toks[j].end()], toks[i].start()))
        i = j + 1
    return runs


def fold(s: str) -> str:
    """Lower-case without accents: "Železný" and "Zelezny" are the same name."""
    return ascii_letters(s.lower())


_PERSON_BEFORE = re.compile(
    r"(?:\b(?:hi|hello|hey|dear|dr|mr|mrs|ms|mx|miss|from|thanks|thank you|cheers|regards|love|with love)[,:]?[ ]+|"
    r"^\s*[-–—@]\s*)$",
    re.I,
)
_FROM_BEFORE = re.compile(r"\bfrom[ ]+$", re.I)
_SENTENCE_START = re.compile(r"(?:^|[.!?:]\s*|[\"'(“]\s*)$")
# "Bright days, ..." / "Cheery regards, ...": a closing line whose first word is capitalised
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
_TOKEN = re.compile(r"[^\W\d_](?:[^\W\d_]|['’-])+")
MAX_SHARE = 0.6  # a name in more than this share of the chats is the user's own name or a common word
SCAN_CHARS = 40_000  # characters of each chat read when looking for names
SHARED_CHATS = 0.25  # names that turn up in at least this share of the smaller name's chats are one business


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
        budget = SCAN_CHARS  # names recur early; the rest of a very long chat adds time, not evidence
        for text, is_title in parts:
            if budget <= 0:
                break
            text = text[:budget]
            budget -= len(text)
            for tok in _TOKEN.findall(text):
                if tok.islower():
                    lower[tok] += 1
            for line in text.split("\n"):
                for m in _name_runs(line):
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
                    elif (
                        _PERSON_BEFORE.search(before)
                        and not (
                            _FROM_BEFORE.search(before) and (len(words) > 1 or words[-1].lower() in BUSINESS_NOUNS)
                        )
                    ) or (
                        len(words) <= 2
                        and (
                            (_AFTER_COMMA.search(prefix) and (len(line.split()) <= 12 or not after.strip(" .!?\"')")))
                            or (not after.strip() and not prefix.strip())
                        )
                    ):
                        st.person += 1
                    if (
                        _ORG_AFTER(after)
                        or re.search(r"(?:\bthe|\bat|@)\s*$", before, re.I)
                        and (_ORG_SUFFIX.match(after) or _AFTER_CLOSING.match(prefix.rsplit(" at", 1)[0] + ","))
                        or words[-1].lower() in BUSINESS_NOUNS
                        or (len(words) > 1 and words[0].lower() in BUSINESS_NOUNS)  # "Café Zola"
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


def _merge_accents(stats: dict[str, _Stats]) -> tuple[dict[str, _Stats], dict[str, set[str]]]:
    """Names that differ only by accents ("Železný", "Zelezny") become one entry, shown with its accents; the other
    spellings seen are returned as aliases."""
    groups: dict[str, list[str]] = {}
    for name in stats:
        groups.setdefault(fold(name), []).append(name)
    out: dict[str, _Stats] = {}
    aliases: dict[str, set[str]] = {}
    for forms in groups.values():
        shown = max(forms, key=lambda f: (any(ord(ch) > 127 for ch in f), len(stats[f].chats), f))
        merged = _Stats(set())
        for f in forms:
            st = stats[f]
            merged.chats |= st.chats
            merged.total += st.total
            merged.person += st.person
            merged.org += st.org
            merged.lead += st.lead
            merged.titles += st.titles
            merged.body += st.body
            if st.body_chats:
                merged.body_chats = (merged.body_chats or set()) | st.body_chats
        out[shown] = merged
        aliases[shown] = {f for f in forms if f != shown}
    return out, aliases


def _coverage(texts: list[str], form: str) -> set[int]:
    low = fold(form)
    pat = re.compile(r"(?<!\w)" + re.escape(low) + r"(?!\w)")
    return {i for i, t in enumerate(texts) if low in t and pat.search(t)}


def _has(text: str, folded_name: str) -> bool:
    return re.search(r"(?<!\w)" + re.escape(folded_name) + r"(?!\w)", text) is not None


def _owned_by(product: str, company: str, texts: list[str]) -> bool:
    """True if some chat or title says "<product> by <company>", "<product> from <company>" or "<company>'s <product>"."""
    p, c = re.escape(product), re.escape(company)
    pat = re.compile(rf"(?<!\w){p}\s+(?:by|from|at|\()\s*(?:the\s+)?{c}(?!\w)|(?<!\w){c}(?:['’]s|['’])\s+{p}(?!\w)")
    return any(pat.search(t) for t in texts)


def suggest_scopes(
    convs: list[Conversation], cfg: Config | None = None, limit: int = 8, info: dict[str, str] | None = None
) -> list[ScopeSuggestion]:
    """Names that recur in several chats, grouped when they turn up in the same chats. A distinctive name that is in
    most chats is the user's one business, not a scope: nothing is suggested for it, and `info["single"]` says so."""
    n = len(convs)
    if n < 4:
        return []
    stats, lower, cap_mid = _scan(convs)
    stats, aliases = _merge_accents(stats)
    texts = [fold(c.title + "\n" + "\n".join(t.text for t in c.turns)) for c in convs]
    title_floor = 2

    title_caps: dict[str, int] = {}  # chat titles that start with the word in capitals ("Acme Studio welcome email")
    for k, v in stats.items():
        title_caps[fold(k.split()[0])] = title_caps.get(fold(k.split()[0]), 0) + v.titles

    def common_word(w: str) -> bool:
        lw = w.lower()
        if title_caps.get(fold(w), 0) >= 2:
            return False  # a word that heads two chat titles in capitals is used as a name
        return lower[lw] >= 3 and lower[lw] >= 2 * cap_mid[lw]

    floor = max(3, round(n * 0.05))
    signoffs: dict[
        int, set[str]
    ] = {}  # chat -> its sign-offs, read when a name looks like a person but is in many chats
    dominant_cover: dict[str, set[int]] = {}
    kept: dict[str, set[int]] = {}
    for name, st in stats.items():
        words = name.split()
        if (
            _is_listed(words)
            or st.lead * 2 >= max(st.body, 1)
            or _CONTRACTION.search(name)
            or (len(words) == 1 and common_word(words[0]) and is_dictionary_word(words[0]))
        ):
            continue
        if len(words) == 1 and words[0].lower() in BUSINESS_NOUNS:
            continue
        if words[0].lower() in _RULE_OPENERS:
            continue  # "Use British", "Keep it short": the start of a rule, not a business
        if st.org == 0 and all(is_dictionary_word(w) for w in words) and len(st.chats) < 3:
            continue  # an ordinary word in a couple of chats is a word
        if (
            len(words) == 1
            and st.body == 0
            or st.org == 0
            and st.titles < 2
            and len(words) == 1
            and len(st.body_chats or ()) < floor
        ):
            continue  # only ever seen in titles or rarely: could be any capitalised word
        looks_like_person = st.org == 0 and (
            st.person * 4 >= st.total or (len(words) == 1 and words[0].lower() in FIRST_NAMES)
        )
        if looks_like_person and not _own_signoff(name, words, _coverage(texts, name) | st.chats, convs, n, signoffs):
            continue  # a person
        if (
            st.org == 0
            and len(words) == 2
            and words[0].lower() in FIRST_NAMES
            and words[1].lower() not in BUSINESS_NOUNS
        ):
            continue  # a person's full name
        if all(common_word(w) and is_dictionary_word(w) for w in words):
            continue  # an invented word typed in lower case in your own messages is the name, not an ordinary word
        cover = _coverage(texts, name) | st.chats
        head0 = words[0]
        if (
            len(cover) < floor
            and len(words) > 1
            and st.org > 0
            and len(head0) >= 4
            and head0[:1].isupper()
            and not is_dictionary_word(head0)
            and fold(head0) not in FIRST_NAMES
            and fold(head0) not in BUSINESS_NOUNS
        ):
            cover = cover | _coverage(texts, head0)  # "Acme Analytics" named twice, "acme" typed in four more chats
        heads_titles = (
            st.titles >= 3 and len(words) >= 2
        )  # "Pennywhistle Copy newsletter": the name of the user's own work
        if (
            len(cover) > n * MAX_SHARE
            and (st.org > 0 or heads_titles)
            and not is_dictionary_word(head0)
            and head0[:1].isupper()
        ):
            dominant_cover.setdefault(head0 if len(words) > 1 else name, cover)  # the user's one business
            if info is not None:
                info.setdefault("single", head0 if len(words) > 1 else name)
            continue
        if len(cover) < (title_floor if st.titles >= 2 else floor) or len(cover) > n * MAX_SHARE:
            continue
        kept[name] = cover

    # the shortest leading part of a name that covers it ("Acme" for "Acme Kayak Tours")
    chosen: dict[str, set[int]] = {}
    for name, cover in sorted(kept.items(), key=lambda kv: (len(kv[0].split()), kv[0])):
        words = name.split()
        form, fc = name, cover
        dominant = False
        for k in range(1, len(words)):
            head = " ".join(words[:k])
            distinctive = (
                k == 1
                and len(head) >= 4
                and head[:1].isupper()
                and not is_dictionary_word(head)
                and fold(head) not in FIRST_NAMES
                and fold(head) not in BUSINESS_NOUNS
            )  # an invented name followed by a descriptor ("Acme Signs"): the name alone is the keyword
            if (
                (head not in stats and not distinctive)
                or _is_listed(words[:k])
                or all(common_word(w) and is_dictionary_word(w) for w in words[:k])
                or words[k - 1] == "&"
            ):
                continue
            hc = _coverage(texts, head)
            if distinctive and len(hc) > n * MAX_SHARE:
                dominant = True
                dominant_cover.setdefault(head, hc)
                if info is not None:
                    info.setdefault("single", head)
                break
            if len(hc) <= n * MAX_SHARE and (distinctive or len(hc) <= max(len(cover) + 2, len(cover) * 1.25)):
                form, fc = head, hc | cover
                for al in aliases.get(name, ()):  # an accented "Acme Tailoring" gives its alias
                    short = " ".join(al.split()[:k])
                    if short != head:
                        aliases.setdefault(head, set()).add(short)
                break
        if dominant:
            continue
        if form in chosen:
            chosen[form] |= fc
        else:
            chosen[form] = set(fc)

    # a name that sits in the chats of two larger names is a client of both, not a business: it must not tie them together
    for name in list(chosen):
        mine = chosen[name]
        homes = [
            o
            for o in chosen
            if o != name and len(chosen[o]) > len(mine) and len(mine & chosen[o]) / max(len(mine), 1) >= SHARED_CLIENT
        ]
        if len(homes) >= 2:
            del chosen[name]

    # names that sit together are one business: a product beside its company. Linked when one text says "<product> by
    # <company>" or "<company>'s <product>", when both are in one message in two or more chats, or when they share a
    # quarter of the smaller name's chats (below, in the grouping)
    raw = [c.title + "\n" + "\n".join(t.text for t in c.turns) for c in convs]
    messages = [[fold(c.title)] + [fold(t.text) for t in c.turns] for c in convs]
    company: dict[str, str] = {}  # product -> the company it is said to belong to
    links: set[frozenset[str]] = set()
    for a in chosen:
        for b in chosen:
            if a == b:
                continue
            both = chosen[a] & chosen[b]  # only chats that name both can link them
            if not both:
                continue
            fa, fb = fold(a), fold(b)
            if _owned_by(fa, fb, [texts[i] for i in both]):
                links.add(frozenset((a, b)))
                company.setdefault(a, b)
            elif a < b and sum(any(_has(m, fa) and _has(m, fb) for m in messages[i]) for i in both) >= 2:
                links.add(frozenset((a, b)))
    forms = sorted(chosen, key=lambda k: (-len(chosen[k]), len(k.split()), k))
    groups: list[tuple[set[int], list[str]]] = []
    for form in forms:
        ks = chosen[form]
        for gs, names in groups:
            small, big = sorted((ks, gs), key=len)
            if (
                len(ks & gs) >= 2
                and len(ks & gs) / max(len(small), 1) >= SHARED_CHATS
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

    covers: list[set[int]] = []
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
        while len(words) > 1 and words[0].lower() in BUSINESS_NOUNS:
            words.pop(0)  # "Café Zola" is the scope "zola"
        name = slug(" ".join(words))
        if name in taken:
            continue
        taken.add(name)
        kws = _shortest(names)
        kws += [al for nm in names if nm in kws for al in sorted(aliases.get(nm, ())) if al not in kws]
        named = [k for k in kws if not _generic(k)]
        if named:  # "Supper Club" beside "Acme" only pulls in other supper clubs; one with an organisation clue is kept
            kws = [
                k
                for k in kws
                if k in named or k in company.values() or (k in stats and stats[k].org > 0) or _head_of_org(k, stats)
            ]
        singles = [k for k in kws if len(k.split()) == 1]
        proper = bool(singles) and all(is_dictionary_word(k) for k in singles)
        hit = {
            i
            for i, (c, t) in enumerate(zip(convs, raw, strict=True))
            if any(keyword_hits(k, t, c.title, proper) for k in kws)
        }
        covers.append(hit)
        out.append(ScopeSuggestion(name, kws, max(len(hit), 1), proper))
        if len(out) >= limit:
            break
    return _simulated(out, covers, n, dominant_cover, info, convs)


MAX_UNSCOPED = 0.75  # scopes that would leave more than this share of the chats unscoped are not suggested
CLIENT_SHARE = 0.7  # a name that is mostly mentioned inside another's chats is that business's client
SHARED_CLIENT = 0.25  # a name with this share of its chats inside each of two larger names' chats is a client of both


def _simulated(
    found: list[ScopeSuggestion],
    covers: list[set[int]],
    n: int,
    dominant: dict[str, set[int]],
    info: dict[str, str] | None,
    convs: list[Conversation] | None = None,
) -> list[ScopeSuggestion]:
    """Try the scopes before offering them. A name whose chats sit mostly inside another business's chats (a client of
    the business, named in its mail) is not a business of its own; and a set of scopes that would send more than three quarters of the
    chats to `unscoped` would gut the build, so it is not suggested at all."""
    keep = list(range(len(found)))
    notes: list[str] = []
    for i in list(keep):
        mine = covers[i]
        owners = [(found[j].keywords[0], covers[j]) for j in keep if j != i and len(covers[j]) > len(mine)]
        owners += list(dominant.items())
        for owner, theirs in owners:
            if mine and len(mine & theirs) / len(mine) >= CLIENT_SHARE:
                keep.remove(i)
                notes.append(f"{found[i].keywords[0]} looks like a client of {owner}, not a separate business")
                break
    if len(keep) >= 2 and convs is not None and _same_rules(covers, keep, convs):
        names = ", ".join(found[i].keywords[0] for i in keep)
        notes.append(
            f"{names} look like clients of one business, not separate businesses: the same rules turn up in the chats "
            "of each, so one skill is fine"
        )
        keep = []
    if keep:
        covered: set[int] = set().union(*(covers[i] for i in keep))
        if n - len(covered) > n * MAX_UNSCOPED:
            notes.append(
                f"these names would leave {n - len(covered)} of your {n} chats without a scope "
                f"({', '.join(found[i].keywords[0] for i in keep)})"
            )
            keep = []
    if info is not None and notes:
        info["skipped"] = "; ".join(notes)
    return [found[i] for i in keep]


OWN_SIGNOFF_SHARE = 0.2  # a capitalised name in this share of the chats, with a sign-off of its own, is a business


def _chat_signoffs(conv: Conversation) -> set[str]:
    from .detect import analyse
    from .rulekinds import structured_rules

    out: set[str] = set()
    found, _ = analyse(conv, 3)
    for tc in found:
        for r in tc.rules:
            for sr in structured_rules(r):
                if sr.kind == "signoff":
                    out.add(fold(sr.value))
    return out


def _own_signoff(
    name: str,
    words: list[str],
    cover: set[int],
    convs: list[Conversation],
    n: int,
    cache: dict[int, set[str]],
) -> bool:
    """A name that looks like a person (it follows "from" or a greeting) but is in a fifth of the chats or more, and
    whose chats carry a sign-off that the other chats do not: a business named like a person ("from Smithson"). Not a
    common first name, and not a name the sign-off itself holds (that is the user's own name)."""
    folded = [c for w in words if (c := re.sub(r"[\W_]+", "", fold(w)))]
    if len(cover) < n * OWN_SIGNOFF_SHARE or len(cover) > n * MAX_SHARE or any(w in FIRST_NAMES for w in folded):
        return False
    for i in cover | set(range(n)):
        if i not in cache:
            cache[i] = _chat_signoffs(convs[i])
    inside: Counter[str] = Counter()
    outside: Counter[str] = Counter()
    for i in range(n):
        for v in cache[i]:
            (inside if i in cover else outside)[v] += 1
    for v, k in inside.items():
        if k >= 2 and k >= 0.4 * len(cover) and outside[v] <= 0.25 * k and not any(w in v for w in folded):
            return True
    return False


def _head_of_org(k: str, stats: dict) -> bool:
    """True when `k` is the leading word of an organisation name ("Acme" of "Acme Signs")."""
    return any(st.org > 0 and name.startswith(k + " ") for name, st in stats.items())


SAME_RULES = 0.6  # this share of the repeated rules is found in two or more of the suggested names' chats


def _same_rules(covers: list[set[int]], keep: list[int], convs: list[Conversation]) -> bool:
    """True when the rules you repeat are the same whichever name the chat is about: a freelancer's clients, not
    businesses with rules of their own. Chats that name two of the names say nothing about either (a client of two
    businesses is in both), so only chats that name exactly one are read. Two names whose repeated rules disagree on a
    sign-off, a spelling or a formality are never clients of one business."""
    from .detect import analyse
    from .recency import dispute_key

    owner: dict[int, int] = {}
    shared_chats: set[int] = set()
    for k in keep:
        for i in covers[k]:
            if i in owner and owner[i] != k:
                shared_chats.add(i)
            owner[i] = k
    per_chat: dict[int, set[str]] = {}
    for i in set(owner) - shared_chats:
        found, _ = analyse(convs[i], 3)
        per_chat[i] = {r for tc in found for r in tc.rules}
    seen: Counter[str] = Counter()
    scopes_of: dict[str, set[int]] = {}
    for i, rules in per_chat.items():
        seen.update(rules)
        for r in rules:
            scopes_of.setdefault(r, set()).add(owner[i])
    repeated = [r for r, n in seen.items() if n >= 2]
    values: dict[str, dict[int, set[str]]] = {}  # axis -> name -> the values it repeats
    for r in repeated:
        if (ck := dispute_key(r)) is not None and ck[0] in ("signoff", "spelling", "formality", "greeting"):
            for k in scopes_of.get(r, ()):
                values.setdefault(ck[0], {}).setdefault(k, set()).add(ck[1])
    for per_name in values.values():
        names = list(per_name.items())
        if any(a_vals != b_vals and not (a_vals & b_vals) for (_, a_vals), (_, b_vals) in combinations(names, 2)):
            return False  # each says something different: separate businesses
    if len(repeated) < 3:
        return False
    shared = sum(len(scopes_of.get(r, ())) >= 2 for r in repeated)
    return shared / len(repeated) >= SAME_RULES


def _generic(keyword: str) -> bool:
    """A keyword made only of ordinary words and business nouns ("Supper Club", "Print Shop")."""
    words = keyword.replace("&", " ").split()
    return len(words) > 1 and all(w.lower() in BUSINESS_NOUNS or is_dictionary_word(w) for w in words)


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
