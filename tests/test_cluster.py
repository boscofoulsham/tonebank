import random

from tonebank import cluster
from tonebank.models import Occurrence, Pair


def occ(text, conv, title="t", date="2026-01-01", pair=None):
    return Occurrence(text, conv, title, date, "s", "email", 3, [], pair)


def test_canon_tokens_concepts():
    a = cluster.canon_tokens("Avoid being too formal.")
    assert (
        a
        == cluster.canon_tokens("Make it less formal")
        == cluster.canon_tokens("more casual please")
        == frozenset({"c_informal"})
    )
    assert cluster.canon_tokens("Make it shorter") == cluster.canon_tokens("too long") == frozenset({"c_short"})
    assert cluster.canon_tokens("more formal") != cluster.canon_tokens("less formal")
    assert cluster.canon_tokens("Avoid sounding like AI") == cluster.canon_tokens("It sounds robotic")
    assert cluster.canon_tokens("the it a") == frozenset({"the", "it", "a"})  # never empty


def test_similar_rules_merge_and_dissimilar_do_not():
    occs = [
        occ("Never open with 'I hope this finds you well'.", "c1"),
        occ("Don't start with 'I hope this finds you well'.", "c2"),
        occ("Stop using 'I hope this finds you well'.", "c3"),
        occ("Make it shorter.", "c4"),
        occ("No emojis.", "c5"),
    ]
    out = cluster.cluster(occs, "s", "email")
    assert [c.seen for c in out] == [3, 1, 1]
    assert out[0].text.lower().count("i hope this finds you well") == 1


def test_recurrence_counts_distinct_conversations():
    occs = [
        occ("Make it shorter.", "c1"),
        occ("Make it shorter.", "c1"),
        occ("Too long.", "c2"),
        occ("No emojis.", "c3"),
    ]
    out = cluster.cluster(occs, "s", "email")
    assert (out[0].seen, out[0].occurrences) == (2, 3)
    assert out[0].text == "Make it shorter."


def test_ranking_prefers_more_chats():
    occs = [occ("No emojis.", "c1")] + [occ("Make it shorter.", f"d{i}") for i in range(4)]
    out = cluster.cluster(occs, "s", "email")
    assert [c.text for c in out] == ["Make it shorter.", "No emojis."]


def test_stable_under_shuffling():
    base = [
        occ(t, f"c{i}")
        for i, t in enumerate(
            [
                "Make it shorter.",
                "Too long.",
                "Keep it brief.",
                "No emojis.",
                "No emoji please.",
                "Avoid being too formal.",
                "Be less formal.",
                "Never say 'circle back'.",
                "Don't say 'circle back'.",
                "Sign off with 'Cheers'.",
            ]
        )
    ]
    first = cluster.cluster(base, "s", "email")
    sig = [(c.id, c.text, c.seen) for c in first]
    rng = random.Random(1)
    for _ in range(10):
        shuffled = base[:]
        rng.shuffle(shuffled)
        assert [(c.id, c.text, c.seen) for c in cluster.cluster(shuffled, "s", "email")] == sig


def test_threshold_changes_grouping():
    occs = [occ("Never say 'circle back' or 'touch base'.", "c1"), occ("Never say 'circle back'.", "c2")]
    assert len(cluster.cluster(occs, "s", "email", 0.3)) == 1
    assert len(cluster.cluster(occs, "s", "email", 1.0)) == 2


def test_examples_limited_and_distinct():
    occs = [occ("Make it shorter.", f"c{i}", pair=Pair(f"before {i}", f"after {i}")) for i in range(5)]
    out = cluster.cluster(occs, "s", "email")
    assert len(out[0].examples) == 2


def test_ids_depend_on_scope_and_task():
    t = cluster.canon_tokens("Make it shorter")
    assert cluster.candidate_id("a", "email", t) != cluster.candidate_id("b", "email", t)
    assert cluster.candidate_id("a", "email", t) == cluster.candidate_id("a", "email", t)
