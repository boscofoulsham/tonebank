"""Token-Jaccard clustering of rule sentences (pure Python, deterministic)."""

from __future__ import annotations

import functools
import hashlib
import math
import re
from collections.abc import Iterable

from .config import UNSCOPED
from .models import Candidate, Occurrence
from .rulekinds import conflict_key, has_spelling_variant
from .rulekinds import identity as _identity
from .termclash import breaks_opener, opener_bans, term_key, term_use

# Concept maps: different wordings of the same correction land on the same token.
_CONCEPTS: list[tuple[re.Pattern[str], str]] = [
    (  # "too chatty / too casual" asks for the opposite of "more casual"
        re.compile(r"\b(?:(?:too|overly|so)\s+|less\s+)(?:chatty|casual|informal|relaxed|conversational|familiar)\b"),
        " c_formal ",
    ),
    (re.compile(r"\bmore\s+(?:formal|professional|polite|businesslike)\b"), " c_formal "),
    (
        re.compile(
            r"\b(?:(?:less|too|overly|so)\s+)?(?:formal|stiff|stuffy|corporate|starchy|businesslike)\b|"
            r"\bless\s+(?:professional|polite)\b|\b(?:casual|casually|relaxed|conversational|informal|"
            r"chatty|chill|laid[- ]back|breezy)\b"
        ),
        " c_informal ",
    ),
    (re.compile(r"\b(?:longer|expand|fuller|more detail\w*)\b"), " c_long "),
    (
        re.compile(
            r"\b(?:(?:too|overly|so)\s+)?(?:long|lengthy|wordy|verbose|rambling|padded)\b|"
            r"\b(?:shorter|shorten|short|brief|briefer|concise|tighter|tighten|trim|succinct|snappy|"
            r"punchier)\b"
        ),
        " c_short ",
    ),
    (
        re.compile(r"\b(?:salesy|sales-y|pushy|promotional|hypey|hype|marketing|advert|spammy|spam|hard sell)\b"),
        " c_salesy ",
    ),
    (
        re.compile(r"\b(?:ai|robotic|robot|chattergen|generic|template|templated|boilerplate|canned)\b"),
        " c_robotic ",
    ),
    (re.compile(r"\b(?:warmer|warm|friendlier|friendly|personal|human|natural|upbeat)\b"), " c_warm "),
    (re.compile(r"\b(?:avoid|never|don't|do not|dont|stop|no|without)\b"), " c_not "),
]
_STOP = set(
    [
        "i",
        "you",
        "your",
        "me",
        "my",
        "we",
        "it",
        "its",
        "this",
        "that",
        "these",
        "those",
        "the",
        "a",
        "an",
        "to",
        "be",
        "is",
        "are",
        "was",
        "were",
        "been",
        "being",
        "am",
        "of",
        "in",
        "on",
        "for",
        "at",
        "as",
        "by",
        "with",
        "and",
        "or",
        "but",
        "if",
        "so",
        "just",
        "also",
        "again",
        "please",
        "make",
        "keep",
        "get",
        "got",
        "give",
        "let",
        "say",
        "said",
        "open",
        "start",
        "begin",
        "write",
        "wrote",
        "use",
        "used",
        "using",
        "sign",
        "put",
        "include",
        "mention",
        "add",
        "call",
        "send",
        "sound",
        "sounds",
        "sounding",
        "feel",
        "feels",
        "read",
        "reads",
        "really",
        "very",
        "bit",
        "little",
        "much",
        "more",
        "less",
        "way",
        "too",
        "like",
        "instead",
        "avoid",
    ]
)


def _stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


identity = functools.lru_cache(maxsize=65536)(_identity)
_PRODUCTS = {"chattergen", "gpt", "claude", "sidekickbot", "twinbot", "ai", "llm", "plainsearch", "excel", "sheets"}
# A sign-off, a greeting, an opener ("never open with 'Hey'") or a limit (words, sentence length, hashtags, emojis,
# exclamation marks, "No emojis") belongs to one business and one kind of writing: it is never moved to the default
# scope, whatever the other businesses say.
NEVER_PROMOTED = (
    "signoff:",
    "greeting:",
    "opener:",
    "limit:",
    "format:emojis",
    "format:exclamation marks",
    "format:hashtags",
)


def canon_tokens(text: str) -> frozenset[str]:
    ident = identity(text)
    if ident is not None:  # a structured rule (a banned phrase, a sign-off, a limit ...) is its own identity
        return frozenset({ident})
    s = text.lower().replace("’", "'")
    for pat, tok in _CONCEPTS:
        s = pat.sub(tok, s)
    toks = re.findall(r"[a-z0-9_']+", s)
    if any(t.startswith("c_") and t != "c_not" for t in toks):
        toks = [t for t in toks if t != "c_not"]  # polarity words only matter next to plain content
    kept = frozenset(_stem(t) for t in toks if t not in _STOP)
    return kept or frozenset(toks)


_QUOTED = re.compile(r"""(?<!\w)['"\u2018\u201c]([^'"\u2019\u201d]{2,}?)['"\u2019\u201d](?!\w)""")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
_NAMED = re.compile(r"\b(?:word|words|phrase|phrases|term|terms|name|sign-?off)\s+([A-Za-z][\w'-]*)", re.I)


def distinguishers(text: str) -> frozenset[str]:
    """What makes one rule differ from a similarly worded one: quoted phrases, numbers, proper names.

    "Never use the word 'delve'" and "Never use the word 'synergy'" share every other token, so token
    similarity alone would merge them and lose one word. Two rules are only ever merged when these match.
    """
    ident = identity(text)
    if ident is not None:
        return frozenset({ident})
    out: set[str] = set()
    for q in _QUOTED.findall(text):
        out.add("q:" + " ".join(re.findall(r"[a-z0-9]+", q.lower())))
    out.update("n:" + n for n in _NUMBER.findall(text))
    out.update("w:" + w.lower() for w in _NAMED.findall(text) if w.lower() not in _STOP)
    words = re.findall(r"[A-Za-z][\w'-]*", _QUOTED.sub(" ", text))
    out.update(
        "c:" + w.lower()
        for w in words[1:]
        if w[0].isupper() and w != "I" and not w.isupper() and w.lower() not in _PRODUCTS
    )
    return frozenset(out)


def jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def candidate_id(scope: str, task: str, tokens: frozenset[str]) -> str:
    key = "|".join([scope, task, ",".join(sorted(tokens))])
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:8]


def _group(occs: list[Occurrence], threshold: float) -> list[tuple[frozenset[str], list[Occurrence]]]:
    """Greedy, order-independent grouping of occurrences by token similarity."""
    by_sig: dict[frozenset[str], list[Occurrence]] = {}
    for o in occs:
        by_sig.setdefault(distinguishers(o.text), []).append(o)
    if len(by_sig) > 1:
        out: list[tuple[frozenset[str], list[Occurrence]]] = []
        for sig in sorted(by_sig, key=lambda x: sorted(x)):
            out += _group_same(by_sig[sig], threshold)
        return out
    return _group_same(occs, threshold)


def _group_same(occs: list[Occurrence], threshold: float) -> list[tuple[frozenset[str], list[Occurrence]]]:
    ordered = sorted(occs, key=lambda o: (o.text.lower(), o.conv_id, o.conv_date))
    tokens = [canon_tokens(o.text) for o in ordered]
    freq: dict[str, int] = {}
    for ts in tokens:
        for t in ts:
            freq[t] = freq.get(t, 0) + 1

    def prefix(ts: frozenset[str]) -> list[str]:
        """Rarest tokens first. Two sets with Jaccard >= threshold always share one in their prefixes."""
        keep = len(ts) - math.ceil(threshold * len(ts) - 1e-9) + 1
        return sorted(ts, key=lambda t: (freq[t], t))[: max(keep, 1)]

    clusters: list[tuple[frozenset[str], list[Occurrence]]] = []
    index: dict[str, list[int]] = {}  # prefix token -> clusters whose seed has it
    for o, toks in zip(ordered, tokens, strict=True):
        pre = prefix(toks)
        near = sorted({i for t in pre for i in index.get(t, ())})
        best, best_sim = None, 0.0
        for i in near:
            sim = jaccard(toks, clusters[i][0])
            if sim >= threshold and sim > best_sim:
                best, best_sim = i, sim
        if best is None:
            clusters.append((toks, [o]))
            for t in pre:
                index.setdefault(t, []).append(len(clusters) - 1)
        else:
            clusters[best][1].append(o)
    return clusters


def _candidate(
    seed: frozenset[str],
    members: list[Occurrence],
    scope: str,
    task: str,
    max_examples: int,
    promoted: list[str],
) -> Candidate:
    convs: dict[str, Occurrence] = {}
    for m in members:
        convs.setdefault(m.conv_id, m)
    counts: dict[str, int] = {}
    for m in members:
        counts[m.text] = counts.get(m.text, 0) + 1
    toks = {t: canon_tokens(t) for t in counts}

    def centrality(t: str, counts: dict[str, int] = counts, toks: dict[str, frozenset[str]] = toks) -> float:
        return sum(n * jaccard(toks[t], toks[u]) for u, n in counts.items())

    rep_text = min(counts, key=lambda t: (-centrality(t), -counts[t], len(t), t))
    rep = next(m for m in members if m.text == rep_text)
    sources = sorted({(m.conv_title, m.conv_date) for m in members}, key=lambda t: (t[1], t[0]))
    dates = [m.conv_date for m in members if m.conv_date]
    undated = any(not m.conv_date for m in members)
    pairs = sorted(
        [m for m in members if m.pair],
        key=lambda m: (len(m.pair.before) + len(m.pair.after), m.conv_id),  # type: ignore[union-attr]
    )
    examples, used, used_before = [], set(), set()
    if promoted:
        max_examples = 0  # one business's drafts never illustrate a rule that every business loads

    def overlaps(b: str) -> bool:
        core = b.removesuffix("...").strip()
        return any(core in u or u in core for u in used_before)

    for m in pairs:
        if m.conv_id not in used and len(examples) < max_examples and not overlaps(m.pair.before):  # type: ignore[union-attr]
            used.add(m.conv_id)
            used_before.add(m.pair.before.removesuffix("...").strip())  # type: ignore[union-attr]
            examples.append(m.pair)
    return Candidate(
        id=candidate_id(scope, task, seed),
        scope=scope,
        task=task,
        text=rep.text,
        seen=len(convs),
        occurrences=len(members),
        sources=sources,
        examples=[e for e in examples if e],
        promoted=promoted,
        confidence=_confidence(members, len(convs)),
        first="" if undated or not dates else min(dates),
        last="" if undated or not dates else max(dates),
        standing=any(m.standing for m in members if not m.fallback),
        scoped=all(m.scoped for m in members if not m.fallback) and any(not m.fallback for m in members),
    )


def _confidence(members: list[Occurrence], chats: int) -> str:
    """High (pre-ticked) only when the rule is supported by two or more independent chats whose extracted values
    agree (members of one group share their value after normalisation), or was stated as a standing rule. A rule
    said once, however exact, is low; so is a rule that only the recurrence guarantee kept (no shape read it)."""
    real = [m for m in members if not m.fallback]
    if not real:
        return "low"
    return "high" if chats >= 2 or any(m.standing for m in real) else "low"


def _rank(out: list[Candidate]) -> list[Candidate]:
    out.sort(key=lambda c: (-c.seen, -c.occurrences, c.text.lower(), c.id))
    return out


def cluster(
    occs: list[Occurrence], scope: str, task: str, threshold: float = 0.5, max_examples: int = 2
) -> list[Candidate]:
    """Cluster occurrences of one (scope, task) group. Input order does not change the result."""
    return _rank([_candidate(seed, m, scope, task, max_examples, []) for seed, m in _group(occs, threshold)])


def cluster_task(
    occs: list[Occurrence],
    task: str,
    default_scope: str,
    threshold: float = 0.5,
    max_examples: int = 2,
    promote: bool = True,
) -> list[Candidate]:
    """Cluster one task's occurrences across scopes.

    A rule seen in two or more scopes is not repeated per business: it is promoted to `default_scope`,
    with the scopes it came from recorded in `promoted`. With promote=False each scope is clustered alone.
    """
    if not promote:
        out: list[Candidate] = []
        for scope in sorted({o.scope for o in occs}):
            out += cluster([o for o in occs if o.scope == scope], scope, task, threshold, max_examples)
        return out
    result = []
    for seed, members in _group(occs, threshold):
        scopes = sorted({m.scope for m in members})
        if len(scopes) >= 2:
            result.append(_candidate(seed, members, default_scope, task, max_examples, scopes))
        else:
            result.append(_candidate(seed, members, scopes[0], task, max_examples, []))
    return _rank(result)


def _independent(scopes: list[str], links: list[set[str]]) -> int:
    """How many businesses the scopes are, when linked scopes count as one."""
    parent = {s: s for s in scopes}

    def root(x: str) -> str:
        while parent[x] != x:
            x = parent[x]
        return x

    for pair in links:
        inside = [s for s in pair if s in parent]
        if len(inside) == 2:
            parent[root(inside[0])] = root(inside[1])
    return len({root(s) for s in scopes})


class _TermClash:
    """Does promoting a rule to the shared scope collide with a word another scope forbids or needs?

    A ban on X clashes when any scope outside the rule's own has a rule that asks for X (a replacement that writes
    it, a sign-off or greeting that contains it, "use 'X'") or drafts that use X. A rule that asks for X clashes when
    a scope outside its own bans X. Unscoped chats count as scopes here."""

    def __init__(
        self,
        occs: list[Occurrence],
        drafts: dict[str, list[str]] | None = None,
        edges: dict[str, list[tuple[str, str]]] | None = None,
    ) -> None:
        self._edges = edges or {}
        self.banned: dict[str, set[str]] = {}
        self.used: dict[str, set[str]] = {}
        self._occs = occs
        self._drafts = drafts or {}
        self._blobs: dict[str, str] | None = None
        self.scopes = {o.scope for o in occs} | set(self._drafts)
        for o in occs:
            banned, used = term_use(o.text)
            for k, sink in ((banned, self.banned), (used, self.used)):
                keys = {t for t in map(term_key, k) if len(t.strip()) > 2}
                if keys:
                    sink.setdefault(o.scope, set()).update(keys)

    def _blob(self, scope: str) -> str:
        if self._blobs is None:
            parts: dict[str, list[str]] = {}
            for o in self._occs:
                if o.pair is not None and o.pair.after:
                    parts.setdefault(o.scope, []).append(term_key(o.pair.after))
            for sc, texts in self._drafts.items():  # the whole text of every accepted draft, not an excerpt
                parts.setdefault(sc, []).extend(texts)
            self._blobs = {s: " ".join(v) for s, v in parts.items()}
        return self._blobs.get(scope, "")

    def _opener_broken(self, verb: str, phrase: str) -> bool:
        """Does an accepted draft or an example of any scope open (or close) the way the ban forbids? Only the opening
        and closing lines count, never the words in the middle."""
        for pairs in self._edges.values():
            if any(
                breaks_opener(verb, closing if verb == "end with" else opening, phrase) for opening, closing in pairs
            ):
                return True
        return any(breaks_opener(verb, o.pair.after, phrase) for o in self._occs if o.pair is not None and o.pair.after)

    def clashes(self, text: str, own: list[str]) -> bool:
        for verb, phrase in opener_bans(text):
            term = term_key(phrase)
            if len(term.strip()) <= 2:
                continue
            if any(k.startswith(term) for keys in self.used.values() for k in keys) or self._opener_broken(
                verb, phrase
            ):
                return True
        banned, used = term_use(text)
        for term in (t for t in map(term_key, banned) if len(t.strip()) > 2):
            if any(term in k for keys in self.used.values() for k in keys):
                return True
            if any(
                term in self._blob(s) for s in self.scopes
            ):  # every scope's drafts, the rule's own scopes too: build checks the same
                return True
        for term in (t for t in map(term_key, used) if len(t.strip()) > 2):
            if any(k in term for s, keys in self.banned.items() if s not in own for k in keys):
                return True
        return False


def cluster_all(
    occs: list[Occurrence],
    default_scope: str,
    threshold: float = 0.5,
    max_examples: int = 2,
    promote: bool = True,
    linked: Iterable[frozenset[str]] = (),
    drafts: dict[str, list[str]] | None = None,
    edges: dict[str, list[tuple[str, str]]] | None = None,
) -> list[Candidate]:
    """Cluster every occurrence across task types and scopes.

    `drafts` maps each scope to the drafts its chats accepted, each as a `term_key` (see harvest.accepted_drafts); a ban is
    not promoted to the shared scope when any other scope's accepted drafts contain the banned phrase. `edges` holds
    the opening and closing of each accepted draft; an opener or closing ban ("Never open with 'Hello'") is checked
    against those, and against nothing in the middle of a draft.

    `linked` lists pairs of scopes whose chats overlap (see harvest.linked_scopes): they may be one business split in
    two, so together they count as a single scope when deciding whether a rule is shared.

    The same rule corrected in an email chat and in a social-post chat is one rule: its task is that
    task when all its occurrences share one, else "general". A rule seen in two or more scopes is promoted
    to `default_scope` (with `promoted` listing the scopes), except sign-offs, which stay in their scope.
    """
    result: list[Candidate] = []
    links = [set(p) for p in linked]
    values: dict[str, dict[str, set[str]]] = {}  # conflict group -> value -> scopes that state it
    for o in occs:
        if (ck := conflict_key(o.text)) is not None:
            values.setdefault(ck[0], {}).setdefault(ck[1], set()).add(o.scope)
    clash = _TermClash(occs, drafts, edges)
    for seed, members in _group(occs, threshold):
        tasks = {m.task for m in members}
        task = next(iter(tasks)) if len(tasks) == 1 else "general"
        ident = next(iter(seed)) if len(seed) == 1 else ""
        if ident.startswith("signoff:"):
            task = "email"
        scopes = sorted({m.scope for m in members})
        named = [sc for sc in scopes if sc not in (default_scope, UNSCOPED)]
        ck = conflict_key(members[0].text)
        contested = ck is not None and any(v != ck[1] for v in values.get(ck[0], {}))
        if contested and ck is not None and ck[1] == "tone":
            # "too long" only clashes when the scopes' own word limits disagree with each other
            contested = len({v for v in values.get(ck[0], {}) if v != "tone"}) >= 2
        if not contested and len(values.get("spelling", {})) > 1 and has_spelling_variant(members[0].text):
            contested = True  # a rule worded in one spelling, while the scopes disagree on spelling
        shared = promote and not contested and not ident.startswith(NEVER_PROMOTED) and _independent(named, links) >= 2
        if shared and any(clash.clashes(t, named) for t in dict.fromkeys(m.text for m in members)):
            shared = False  # another scope forbids or needs a word this rule is about
        if shared:
            result.append(
                _candidate(seed, [m for m in members if m.scope in named], default_scope, task, max_examples, named)
            )
            for sc in (x for x in scopes if x not in named):  # unscoped chats never count towards `everywhere`
                result.append(_candidate(seed, [m for m in members if m.scope == sc], sc, task, max_examples, []))
        else:
            for sc in scopes:
                result.append(_candidate(seed, [m for m in members if m.scope == sc], sc, task, max_examples, []))
    return _rank(result)
