"""Token-Jaccard clustering of rule sentences (pure Python, deterministic)."""

from __future__ import annotations

import hashlib
import re

from .models import Candidate, Occurrence

# Concept maps: different wordings of the same correction land on the same token.
_CONCEPTS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bmore\s+(?:formal|professional|polite|businesslike)\b"), " c_formal "),
    (
        re.compile(
            r"\b(?:(?:less|too|overly|so)\s+)?(?:formal|stiff|stuffy|corporate|starchy|businesslike)\b|"
            r"\bless\s+(?:professional|polite)\b|\b(?:casual|casually|relaxed|conversational|informal|"
            r"chatty|friendlier|friendly)\b"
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
    (re.compile(r"\b(?:warmer|warm|personal|human|natural)\b"), " c_warm "),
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


def canon_tokens(text: str) -> frozenset[str]:
    s = text.lower().replace("’", "'")
    for pat, tok in _CONCEPTS:
        s = pat.sub(tok, s)
    toks = re.findall(r"[a-z0-9_']+", s)
    if any(t.startswith("c_") and t != "c_not" for t in toks):
        toks = [t for t in toks if t != "c_not"]  # polarity words only matter next to plain content
    kept = frozenset(_stem(t) for t in toks if t not in _STOP)
    return kept or frozenset(toks)


def jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def candidate_id(scope: str, task: str, tokens: frozenset[str]) -> str:
    key = "|".join([scope, task, ",".join(sorted(tokens))])
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:8]


def cluster(
    occs: list[Occurrence], scope: str, task: str, threshold: float = 0.5, max_examples: int = 2
) -> list[Candidate]:
    """Cluster occurrences of one (scope, task) group. Input order does not change the result."""
    ordered = sorted(occs, key=lambda o: (o.text.lower(), o.conv_id, o.conv_date))
    clusters: list[tuple[frozenset[str], list[Occurrence]]] = []
    for o in ordered:
        toks = canon_tokens(o.text)
        best, best_sim = None, 0.0
        for i, (seed, _) in enumerate(clusters):
            sim = jaccard(toks, seed)
            if sim >= threshold and sim > best_sim:
                best, best_sim = i, sim
        if best is None:
            clusters.append((toks, [o]))
        else:
            clusters[best][1].append(o)
    out: list[Candidate] = []
    for seed, members in clusters:
        convs: dict[str, Occurrence] = {}
        for m in members:
            convs.setdefault(m.conv_id, m)
        toksets = [canon_tokens(m.text) for m in members]

        def centrality(i: int, toksets: list[frozenset[str]] = toksets) -> float:
            return sum(jaccard(toksets[i], t) for t in toksets)

        texts = [m.text for m in members]
        rep_i = min(
            range(len(members)),
            key=lambda i: (-centrality(i), -texts.count(texts[i]), len(texts[i]), texts[i]),
        )
        rep = members[rep_i]
        sources = sorted({(m.conv_title, m.conv_date) for m in members}, key=lambda t: (t[1], t[0]))
        pairs = sorted(
            [m for m in members if m.pair],
            key=lambda m: (len(m.pair.before) + len(m.pair.after), m.conv_id),  # type: ignore[union-attr]
        )
        examples, used = [], set()
        for m in pairs:
            if m.conv_id not in used and len(examples) < max_examples:
                used.add(m.conv_id)
                examples.append(m.pair)
        out.append(
            Candidate(
                id=candidate_id(scope, task, seed),
                scope=scope,
                task=task,
                text=rep.text,
                seen=len(convs),
                occurrences=len(members),
                sources=sources,
                examples=[e for e in examples if e],
            )
        )
    out.sort(key=lambda c: (-c.seen, -c.occurrences, c.text.lower(), c.id))
    return out
