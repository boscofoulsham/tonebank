import json
import zipfile

import pytest
from conftest import make_conv

from tonebank import parsers
from tonebank.errors import UserError


def test_parse_ts_variants():
    assert parsers.parse_ts("2026-03-02T09:14:00.123456Z").year == 2026
    assert parsers.parse_ts("2026-03-02T09:14:00.1Z").microsecond == 100000  # 3.10 would reject this raw
    assert parsers.parse_ts("2026-03-02").day == 2
    assert parsers.parse_ts("2026-03-02T09:14:00+01:00").utcoffset() is not None
    assert parsers.parse_ts(1_775_000_000).year == 2026
    assert parsers.parse_ts(1_775_000_000_000).year == 2026
    for bad in (None, "", "yesterday", True, [], {}):
        assert parsers.parse_ts(bad) is None


def test_export_text_field_and_content_blocks():
    data = [
        make_conv("a", "Plain text", [("human", "hi"), ("assistant", "hello"), ("human", "no, shorter")]),
        make_conv("b", "Blocks", [("human", "hi"), ("assistant", "hello")], blocks=True),
    ]
    convs, warns = parsers.parse_claude_ai_data(data, "x")
    assert warns == []
    assert [c.title for c in convs] == ["Plain text", "Blocks"]
    assert [t.role for t in convs[0].turns] == ["human", "assistant", "human"]
    assert convs[1].turns[0].text == "hi"  # taken from content[] because text is empty


def test_export_content_blocks_win_over_text_and_ignore_other_blocks():
    msg = {
        "sender": "assistant",
        "text": "stale",
        "content": [
            {"type": "thinking", "thinking": "secret"},
            {"type": "text", "text": "real"},
            {"type": "tool_use", "name": "x", "input": {}},
            {"type": "text", "text": "more"},
        ],
    }
    convs, _ = parsers.parse_claude_ai_data(
        [{"uuid": "u", "name": "n", "chat_messages": [{"sender": "human", "text": "q"}, msg]}]
    )
    assert convs[0].turns[1].text == "real\n\nmore"


def test_export_attachments_are_not_part_of_the_turn():
    m = {"sender": "human", "text": "look", "attachments": [{"extracted_content": "don't never stop"}]}
    convs, _ = parsers.parse_claude_ai_data(
        [{"uuid": "u", "chat_messages": [m, {"sender": "assistant", "text": "ok"}]}]
    )
    assert convs[0].turns[0].text == "look"


def test_export_tolerates_garbage():
    data = [
        "not an object",
        {"uuid": "no-messages"},
        {"uuid": "empty", "chat_messages": []},
        {"uuid": "weird", "chat_messages": ["x", {"sender": "system", "text": "s"}, {"sender": None, "text": "t"}]},
        make_conv(
            "ok",
            "",
            [("human", "Write a long first line that should become the title of this chat okay"), ("assistant", "ok")],
        ),
        {"chat_messages": [{"sender": "human", "text": "q"}, {"sender": "assistant", "text": "a"}]},  # no uuid
    ]
    convs, warns = parsers.parse_claude_ai_data(data, "f")
    assert len(convs) == 2
    assert convs[0].title.endswith("...") and len(convs[0].title) <= 63
    assert convs[1].id.startswith("f#")
    assert len(warns) == 3 and "message without a sender (1)" in warns[2]


def test_export_merges_assistant_turns_never_user_messages_and_drops_empty():
    convs, _ = parsers.parse_claude_ai_data(
        [
            {
                "uuid": "u",
                "chat_messages": [
                    {"sender": "human", "text": "a"},
                    {"sender": "human", "text": "b"},
                    {"sender": "assistant", "text": "   "},
                    {"sender": "assistant", "text": "c"},
                ],
            }
        ]
    )
    assert [(t.role, t.text) for t in convs[0].turns] == [("human", "a"), ("human", "b"), ("assistant", "c")]


def test_export_top_level_shapes():
    one = make_conv("a", "n", [("human", "x"), ("assistant", "y")])
    assert len(parsers.parse_claude_ai_data(one)[0]) == 1
    assert len(parsers.parse_claude_ai_data({"conversations": [one, one]})[0]) == 2
    with pytest.raises(UserError):
        parsers.parse_claude_ai_data({"foo": 1})
    with pytest.raises(UserError):
        parsers.parse_claude_ai_data("str")


def test_load_zip_dir_and_file_agree(tmp_path, write_export):
    data = [make_conv("a", "n", [("human", "x"), ("assistant", "y")])]
    d = write_export(data)
    zpath = tmp_path / "e.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr("nested/conversations.json", json.dumps(data))
        zf.writestr("users.json", "[]")
    for p in (d, zpath, d / "conversations.json"):
        convs, _ = parsers.load_claude_ai(p)
        assert [c.id for c in convs] == ["a"]


def test_load_multi_part_export_keeps_every_copy(tmp_path):
    a = make_conv("a", "n", [("human", "x"), ("assistant", "y")])
    b = make_conv("b", "n", [("human", "x"), ("assistant", "y")])
    d = tmp_path / "e"
    d.mkdir()
    (d / "conversations-000.json").write_text(json.dumps([a, b]))
    (d / "conversations-001.json").write_text(json.dumps([b]))
    convs, _ = parsers.load_claude_ai(d)
    assert sorted(c.id for c in convs) == ["a", "b", "b"]  # harvest merges copies by message id


def test_load_errors(tmp_path):
    with pytest.raises(UserError, match="no conversations.json"):
        parsers.load_claude_ai(tmp_path)
    bad = tmp_path / "conversations.json"
    bad.write_text("{not json")
    with pytest.raises(UserError, match="not valid JSON"):
        parsers.load_claude_ai(bad)
    z = tmp_path / "x.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("other.txt", "hi")
    with pytest.raises(UserError, match="no conversations.json"):
        parsers.load_claude_ai(z)
    with pytest.raises(UserError, match="not found"):
        parsers.load_source(tmp_path / "missing")


def test_oversize_member_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(parsers, "MAX_JSON_BYTES", 10)
    p = tmp_path / "conversations.json"
    p.write_text("[" + " " * 50 + "]")
    with pytest.raises(UserError, match="1 GiB"):
        parsers.load_claude_ai(p)
    z = tmp_path / "x.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("conversations.json", "[" + " " * 50 + "]")
    convs, warnings = parsers.load_claude_ai(z)  # a zip member is a warning, not an abort (round 24)
    assert convs == [] and any("1 GiB" in w for w in warnings)


def test_zip_is_never_extracted(tmp_path, monkeypatch):
    z = tmp_path / "evil.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr(
            "../../escape/conversations.json", json.dumps([make_conv("a", "n", [("human", "x"), ("assistant", "y")])])
        )
    monkeypatch.chdir(tmp_path)
    convs, _ = parsers.load_claude_ai(z)
    assert len(convs) == 1
    assert not (tmp_path.parent / "escape").exists()


# ---- Claude Code


def ev(typ, content, **extra):
    return json.dumps(
        {
            "type": typ,
            "timestamp": "2026-10-01T10:00:00Z",
            "sessionId": "s1",
            "message": {"role": typ, "content": content},
            **extra,
        }
    )


def test_claude_code_filters_noise():
    lines = [
        json.dumps({"type": "summary", "summary": "My session"}),
        ev("user", "Write a thing"),
        ev(
            "assistant",
            [{"type": "text", "text": "Sure"}, {"type": "tool_use", "id": "1", "name": "Bash", "input": {}}],
        ),
        ev("user", [{"type": "tool_result", "tool_use_id": "1", "content": "out"}]),
        ev("assistant", [{"type": "thinking", "thinking": "hmm"}]),
        ev("user", "<command-name>/clear</command-name>"),
        ev("user", "<local-command-stdout>x</local-command-stdout>"),
        ev("user", "Caveat: customers read these, so no jargon."),
        ev("user", "<command-name>/tidy</command-name>\n<command-args>Never use leverage</command-args>"),
        ev("user", "meta line", isMeta=True),
        ev("user", "side chain", isSidechain=True),
        ev("user", "compact", isCompactSummary=True),
        ev("user", [{"type": "text", "text": "<system-reminder>x</system-reminder>"}]),
        json.dumps({"type": "system", "subtype": "init"}),
        json.dumps({"type": "file-history-snapshot"}),
        "garbage",
        "[1, 2]",
        "",
        json.dumps(
            {
                "type": "assistant",
                "message": {
                    "role": "assistant",
                    "model": "<synthetic>",
                    "content": [{"type": "text", "text": "No response requested."}],
                },
            }
        ),
        ev("user", [{"type": "text", "text": "No, shorter"}]),
    ]
    conv, bad = parsers.parse_claude_code_lines(lines, "/x/s1.jsonl")
    assert bad == 2
    assert conv.title == "My session"
    assert conv.id.endswith("s1.jsonl")
    assert [(t.role, t.text) for t in conv.turns] == [
        ("human", "Write a thing"),
        ("assistant", "Sure"),
        ("human", "Caveat: customers read these, so no jargon."),  # a user's words are never dropped for their text
        ("human", "Never use leverage"),  # the arguments typed after a slash command
        ("human", "No, shorter"),
    ]


def test_claude_code_empty_returns_none():
    assert parsers.parse_claude_code_lines([json.dumps({"type": "system"})], "x.jsonl")[0] is None


def test_claude_code_dir_layout(tmp_path):
    proj = tmp_path / "proj-a"
    proj.mkdir()
    (proj / "s.jsonl").write_text(
        "\n".join([ev("user", "hi there"), ev("assistant", [{"type": "text", "text": "yo"}])])
    )
    deep = proj / "s" / "subagents"
    deep.mkdir(parents=True)
    (deep / "agent.jsonl").write_text(ev("user", "subagent"))
    convs, _ = parsers.load_claude_code(tmp_path)
    assert len(convs) == 1
    assert convs[0].source == "claude-code"
    assert parsers.load_claude_code(proj / "s.jsonl")[0][0].id == str((proj / "s.jsonl").resolve())
    with pytest.raises(UserError, match="not found"):
        parsers.load_claude_code(tmp_path / "nope")


def test_default_claude_code_dir_env(monkeypatch, tmp_path):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    assert parsers.default_claude_code_dir() == tmp_path / "projects"
    monkeypatch.delenv("CLAUDE_CONFIG_DIR")
    assert parsers.default_claude_code_dir().name == "projects"


# ---- transcripts


def test_transcript_markers():
    text = "intro line\nUser: write an email\nthanks\nAssistant: Dear Sir,\n\nbody\n**User:** no, shorter\n## Assistant\nHi.\n"
    conv = parsers.parse_transcript_text(text, "chat.md")
    assert [(t.role, t.text) for t in conv.turns] == [
        ("human", "write an email\nthanks"),
        ("assistant", "Dear Sir,\n\nbody"),
        ("human", "no, shorter"),
        ("assistant", "Hi."),
    ]
    assert conv.title == "write an email thanks"[:60] or conv.title.startswith("write an email")
    assert parsers.parse_transcript_text("just prose, no markers", "x.md") is None


def test_load_source_dispatch(tmp_path, write_export):
    d = write_export([make_conv("a", "n", [("human", "x"), ("assistant", "y")])])
    assert parsers.load_source(d)[0][0].source == "claude.ai"
    t = tmp_path / "t"
    t.mkdir()
    (t / "a.md").write_text("User: hi\nAssistant: yo\n")
    (t / "b.txt").write_text("Human: hi\nClaude: yo\n")
    assert len(parsers.load_source(t)[0]) == 2
    assert parsers.load_source(t / "a.md")[0][0].source == "transcript"
    j = tmp_path / "p"
    (j / "q").mkdir(parents=True)
    (j / "q" / "s.jsonl").write_text(ev("user", "hi") + "\n" + ev("assistant", [{"type": "text", "text": "yo"}]))
    assert parsers.load_source(j)[0][0].source == "claude-code"
    assert parsers.load_source(j / "q" / "s.jsonl")[0][0].source == "claude-code"
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(UserError, match="nothing recognisable"):
        parsers.load_source(empty)
    junk = tmp_path / "junk.dat"
    junk.write_text("nothing")
    with pytest.raises(UserError, match="no 'User:'"):
        parsers.load_source(junk)
