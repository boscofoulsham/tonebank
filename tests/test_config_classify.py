import pytest

from tonebank import classify, config
from tonebank.errors import UserError
from tonebank.models import Conversation, Turn


def conv(title, text):
    return Conversation("c", title, None, [Turn("human", text), Turn("assistant", "ok")], "claude.ai")


def test_task_classification():
    assert classify.classify_task(conv("x", "Write an email to my supplier, subject line please")) == "email"
    assert classify.classify_task(conv("x", "Write an Snapboard post with a caption and hashtags")) == "social"
    assert classify.classify_task(conv("x", "Fix this python function, there is a bug in the script")) == "code"
    assert classify.classify_task(conv("x", "Draft the README documentation and a policy document")) == "docs"
    assert classify.classify_task(conv("x", "Give me a packing list for Tarnholt")) == "general"
    assert classify.classify_task(conv("Email to Sam", "something")) == "email"  # title counts triple


def test_single_keyword_is_not_enough():
    assert classify.classify_task(conv("x", "mention the report")) == "general"


def test_scope_assignment():
    cfg = config.parse_config({"scopes": {"bakery": {"keywords": ["Crumb & Co"]}, "bikes": {"keywords": ["Spoke"]}}})
    assert classify.assign_scope(conv("x", "Crumb & Co needs bread"), cfg) == "bakery"
    assert classify.assign_scope(conv("Spoke repairs", "Crumb & Co once"), cfg) == "bikes"  # title weighs more
    assert classify.assign_scope(conv("x", "nothing relevant"), cfg) == "unscoped"
    assert classify.assign_scope(conv("x", "Spokesperson"), cfg) == "unscoped"  # whole words only
    assert classify.assign_scope(conv("x", "anything"), config.Config()) == "everywhere"


def test_config_valid_and_defaults():
    cfg = config.parse_config(
        {
            "redact_names": ["Sam"],
            "threshold": 4,
            "similarity": 0.6,
            "default_scope": "general",
            "polish_model": "m",
            "scopes": {"A b": {"keywords": [" x "]}},
        }
    )
    assert cfg.threshold == 4 and cfg.similarity == 0.6 and cfg.scopes == {"A b": ["x"]}
    assert cfg.scope_order() == ["A b", "general", "unscoped"]
    d = config.Config()
    assert (d.threshold, d.similarity, d.default_scope) == (3, 0.5, "everywhere")


@pytest.mark.parametrize(
    "data",
    [
        {"nope": 1},
        {"redact_names": "Sam"},
        {"redact_names": [1]},
        {"threshold": 0},
        {"threshold": True},
        {"threshold": "3"},
        {"similarity": 0},
        {"similarity": 1.5},
        {"default_scope": ""},
        {"polish_model": ""},
        {"scopes": []},
        {"scopes": {"a": []}},
        {"scopes": {"a": {"keywords": []}}},
        {"scopes": {"a": {"keywords": [""]}}},
        {"scopes": {"a": {"keywords": [1]}}},
        {"scopes": {"Bike Shop": {"keywords": ["x"]}, "bike-shop": {"keywords": ["y"]}}},
        {"scopes": {"everywhere": {"keywords": ["x"]}}},
    ],
)
def test_config_errors(data):
    with pytest.raises(UserError):
        config.parse_config(data)


def test_load_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert config.load_config(None).scopes == {}
    (tmp_path / "tonebank.toml").write_text('[scopes.a]\nkeywords = ["x"]\n')
    assert list(config.load_config(None).scopes) == ["a"]
    with pytest.raises(UserError, match="not found"):
        config.load_config("missing.toml")
    bad = tmp_path / "bad.toml"
    bad.write_text("[scopes\n")
    with pytest.raises(UserError, match="invalid TOML"):
        config.load_config(bad)
    bad.write_bytes(b"\xff\xfe")
    with pytest.raises(UserError):
        config.load_config(bad)


def test_slug():
    assert config.slug("Bike Shop!") == "bike-shop"
    assert config.slug("---") == "scope"
    assert len(config.slug("a" * 100, 10)) == 10


def test_classification_only_looks_at_the_start_of_long_chats():
    filler = "plain words " * 2000  # > TEXT_CAP characters
    late = conv("x", filler + " email email email email subject line inbox")
    assert classify.classify_task(late) == "general"
    early = conv("x", "email email email subject line " + filler)
    assert classify.classify_task(early) == "email"
