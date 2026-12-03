"""Recall and precision on two invented, realistic exports, with the measured numbers as floors.

review3_make.py is the reviewer's generator (36 chats, 3 businesses); second_make.py is a second export
with different businesses and phrasing, written after the detector was built. See README, "How well it works".
Scoring is by tests/realistic/harness.py, whose claim parser is separate from the detector.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from realistic import harness as H  # noqa: E402

CASES = {
    "review3": ("review3_make.py", H.REVIEW3_CONFIG, H.REVIEW3_TRUTH),
    "second": ("second_make.py", H.SECOND_CONFIG, H.SECOND_TRUTH),
}


@pytest.fixture(scope="module", params=sorted(CASES))
def result(request):
    script, cfg, truth = CASES[request.param]
    return request.param, H.evaluate(script, cfg, truth)


def test_recall_floor(result):
    name, r = result
    assert r["planted"] >= 40
    assert r["recall"] >= 0.95, (name, r["missed"])


def test_precision_floor(result):
    name, r = result
    assert r["precision"] >= 0.95, (name, r["wrong"])


def test_signoffs_never_leak_into_the_everywhere_skill(result):
    _, r = result
    assert not [x for x in r["skills"]["everywhere"] if "Sign off" in x or "Open with" in x]


def test_each_ban_list_is_one_rule_per_skill(result):
    _, r = result
    for rules in r["skills"].values():
        assert sum(x.startswith("Never use these words") for x in rules) <= 1
