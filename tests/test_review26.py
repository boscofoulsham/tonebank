"""Fixes after the round 26 review: messages typed while Claude Code works, records of an unknown kind, line separators
inside JSON strings, half an emoji, names across a chunk join, and `projects` folders with test data in them. Invented
data only. The shape of the queue lines is the one Claude Code 2.1.358 wrote in a local run (see README, Limits)."""

import json
import re
import zipfile
from pathlib import Path

import pytest

from tonebank import candidates as cand
from tonebank import parsers
from tonebank.cli import main
from tonebank.config import Config, load_config
from tonebank.harvest import _redact, harvest
from tonebank.redact import compile_names, redact

ROOT = Path(__file__).resolve().parent.parent
FIX = Path(__file__).parent / "fixtures" / "review26"
BASE = {"sessionId": "s1", "cwd": "/home/dev/tallowmere-site"}
NOTE = "<task-notification>\n<task-id>b1</task-id>\n<summary>Command completed</summary>\n</task-notification>"


def at(n):
    return f"2026-05-01T10:00:{n:02d}.000Z"


def user(n, text, **extra):
    return {**BASE, "type": "user", "uuid": f"u{n}", "timestamp": at(n), "message": {"content": text}, **extra}


def reply(n, text="Done."):
    return {**BASE, "type": "assistant", "uuid": f"a{n}", "timestamp": at(n), "message": {"content": text}}


def queued(n, prompt, mode="prompt", source="", **extra):
    a = {"type": "queued_command", "prompt": prompt, "timestamp": at(n), **extra}
    a |= {"commandMode": mode} if mode else {}
    a |= {"source_uuid": source} if source else {}
    return {**BASE, "type": "attachment", "uuid": f"q{n}", "timestamp": at(n), "attachment": a}


def op(n, operation, content=None):
    ev = {"type": "queue-operation", "operation": operation, "timestamp": at(n), "sessionId": "s1"}
    return ev if content is None else {**ev, "content": content}


def dump(events):
    return ("\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n").encode("utf-8", "surrogatepass")


def read(events):
    conv, warnings = parsers._read_session(dump(events), "s.jsonl")
    return [t.text for t in conv.turns if t.role == "human"] if conv else [], warnings


def run(tmp_path, src, *args):
    code = main(["harvest", str(src), "--out", str(tmp_path / "o"), "--force", *args])
    md = tmp_path / "o" / "candidates.md"
    return code, re.findall(r"^- \[ \] (.*?) <!--", md.read_text(encoding="utf-8"), re.M) if md.exists() else []


# ------------------------------------------------------------------ H1: messages typed while Claude Code is working


def test_a_message_taken_up_in_the_middle_of_a_turn_is_listed_once_with_its_own_time():
    text = "Never say 'passionate'."
    events = [
        op(1, "enqueue", "Rewrite the About page."),
        op(1, "dequeue"),
        user(1, "Rewrite the About page."),
        reply(2, "Looking."),
        op(3, "enqueue", text),
        user(4, [{"type": "tool_result", "content": "ok"}]),
        queued(3, text, source="c3", hostsOwnTurn=True, rowSource="local"),
        op(5, "remove", text),
        reply(6),
    ]
    assert read(events) == (["Rewrite the About page.", text], [])
    conv, _ = parsers._read_session(dump(events), "s.jsonl")
    (turn,) = [t for t in conv.turns if t.text == text]
    assert (turn.uid, turn.ts) == ("c3", parsers.parse_ts(at(3)))


@pytest.mark.parametrize("mode", ["prompt", None])
def test_a_queued_message_in_blocks_is_listed_whole(mode):
    blocks = [
        {"type": "text", "text": "Under 80 words."},
        {"type": "image", "source": {}},
        {"type": "text", "text": "No emojis."},
    ]
    events = [user(1, "Go."), op(2, "enqueue"), queued(2, blocks, mode), op(3, "remove", "Under 80 words.\nNo emojis.")]
    assert read(events) == (["Go.", "Under 80 words.\n\nNo emojis."], [])


@pytest.mark.parametrize("mode", ["task-notification", "bash", "orphaned-permission", "poll-event"])
def test_queue_entries_that_are_not_messages_are_left_out(mode):
    events = [user(1, "Go."), op(2, "enqueue", "Nobody typed this."), queued(2, "Nobody typed this.", mode)]
    assert read(events) == (["Go."], [])


@pytest.mark.parametrize(
    "kind",
    [
        "task-notification",
        "coordinator",
        "auto-continuation",
        "plugin",
        "peer",
        "observer",
        "observer-activity",
        "slack-ping",
    ],
)
def test_messages_of_other_programs_are_left_out_and_yours_are_kept(kind):
    other = {"origin": {"kind": kind}}
    events = [
        user(1, "Go.", origin={"kind": "human"}),
        op(2, "enqueue", "Nobody typed this."),
        queued(2, "Nobody typed this.", **other),
        op(3, "enqueue", "Nor this."),
        user(3, "Nor this.", **other),
        queued(4, "Keep it short.", origin={"kind": "human"}),
        queued(5, "Said on a call.", origin={"kind": "voice-call"}),
    ]
    assert read(events) == (["Go.", "Keep it short.", "Said on a call."], [])


def test_a_task_notification_is_no_message_wherever_it_stands():
    events = [user(1, "Go."), op(2, "enqueue", NOTE), queued(3, NOTE, None), user(4, NOTE)]
    assert read(events) == (["Go."], [])
    events = [user(1, "Go."), op(2, "enqueue", "<agent-message from='x'>Nobody typed this.</agent-message>")]
    assert read(events) == (["Go."], [])


def test_a_queued_message_that_also_stands_as_a_user_line_is_listed_once():
    text = "Never say 'bespoke'."
    same_words = [user(1, "Go."), queued(2, text, source="c2"), reply(3), user(4, text), reply(5)]
    assert read(same_words)[0] == ["Go.", text]
    same_id = [user(1, "Go."), queued(2, text, source="u5"), user(3, "Shorter."), user(5, text + " Ever.")]
    assert read(same_id)[0] == ["Go.", "Shorter.", text + " Ever."]
    id_first = [user(1, "Go."), user(5, text), queued(6, text, source="u5")]
    assert read(id_first)[0] == ["Go.", text]


def test_the_same_words_said_again_later_are_a_second_message():
    events = [queued(1, "Shorter.", source="c1"), user(2, "Warmer."), user(3, "Shorter.")]
    assert read(events)[0] == ["Shorter.", "Warmer.", "Shorter."]


def test_a_message_that_only_the_queue_log_holds_is_listed_at_its_place():
    """The session ended before the message was taken up, or an old version wrote no attachment."""
    killed = [user(1, "Go."), op(2, "enqueue", NOTE), op(3, "enqueue", "Never say 'bespoke'.")]
    assert read(killed) == (["Go.", "Never say 'bespoke'."], [])
    old = [user(1, "Go."), op(2, "enqueue", "Use 'we'."), op(3, "remove", "Use 'we'."), reply(4), user(5, "Thanks.")]
    assert read(old)[0] == ["Go.", "Use 'we'.", "Thanks."]
    only_removed = [user(1, "Go."), op(3, "remove", "Use 'we'.")]
    assert read(only_removed)[0] == ["Go.", "Use 'we'."]


def test_what_the_queue_log_repeats_in_another_form_is_not_listed_again():
    args = "<command-name>/review</command-name>\n<command-message>review</command-message>\n<command-args>be brief</command-args>"
    events = [
        op(1, "enqueue", "/review be brief"),
        user(1, args),
        op(2, "enqueue", "/clear"),
        op(3, "enqueue", "ls -la"),
        user(3, "<bash-input>ls -la</bash-input>"),
        op(4, "enqueue", "Shorten this: [Pasted text #1 +2 lines] please"),
        user(4, "Shorten this: one\ntwo\nthree please"),
        op(5, "enqueue", "Written by a hook"),
        user(5, "Written by a hook", isMeta=True),
    ]
    assert read(events)[0] == ["be brief", "Shorten this: one\ntwo\nthree please"]
    assert read([user(1, "Go."), op(2, "enqueue", "[Pasted text #1] now")])[0] == ["Go.", "[Pasted text #1] now"]


@pytest.mark.parametrize("zipped", [False, True])
def test_queued_messages_reach_the_list_from_a_folder_and_from_a_zip(tmp_path, zipped, capsys):
    raw = dump([user(1, "Rewrite it."), queued(2, "Never say 'passionate'."), op(3, "enqueue", "Use 'we'."), reply(4)])
    src = tmp_path / "src"
    name = "projects/-home-dev-tallowmere-site/a.jsonl"
    if zipped:
        src.mkdir()
        with zipfile.ZipFile(src / "b.zip", "w") as zf:
            zf.writestr(name, raw)
    else:
        (src / name).parent.mkdir(parents=True)
        (src / name).write_bytes(raw)
    assert run(tmp_path, src) == (0, ["Rewrite it.", "Never say 'passionate'.", "Use 'we'."])
    assert capsys.readouterr().err == ""


# ------------------------------------------------------------------ records of an unknown kind


@pytest.mark.parametrize(
    ("event", "named"),
    [
        ({"type": "typed-later", "prompt": "Shorter."}, "line `typed-later` (1)"),
        ({"type": "typed-later", "data": {"note": "never say this"}}, "line `typed-later` (1)"),
        ({"display": "never say this"}, "line without a type (1)"),
        ({"type": "user", "words": "never say this"}, "line `user` without a message (1)"),
        ({"type": "attachment", "attachment": {"type": "late_note", "text": "Shorter."}}, "attachment `late_note` (1)"),
        ({"type": "attachment", "attachment": "never say this"}, "attachment without a type (1)"),
        (queued(2, "Shorter.", "dictation"), "queued command of mode `dictation` (1)"),
        (queued(2, [{"type": "voice", "transcript": "Shorter."}]), "message block `voice` (1)"),
        (user(2, [{"type": "voice", "transcript": "Shorter."}]), "message block `voice` (1)"),
    ],
)
def test_a_record_of_an_unknown_kind_that_could_hold_your_words_is_counted_and_named(event, named):
    texts, warnings = read([user(1, "Go."), event, reply(9)])
    assert texts == ["Go."] and len(warnings) == 1
    assert "1 record(s) of a kind tonebank does not know" in warnings[0] and named in warnings[0]


def test_unknown_records_without_words_and_known_ones_give_no_warning():
    quiet = [
        {"type": "new-state", "sessionId": "never say this", "count": 3, "level": "high", "on": True, "none": None},
        {"type": "last-prompt", "lastPrompt": "Go now please."},
        {"type": "api-request-blob", "message": {"role": "user", "content": "Go now please."}},
        {"type": "attachment", "attachment": {"type": "skill_listing", "content": "a long list of skills"}},
        {"type": "attachment", "attachment": {"type": "hook_new_thing", "content": "what a hook said"}},
    ]
    assert read([user(1, "Go."), *quiet]) == (["Go."], [])


def test_the_warning_lists_a_few_kinds_and_counts_the_rest():
    _, (w,) = read([user(1, "Go."), *({"type": f"k{i}", "text": "Hi there"} for i in (1, 1, 2, 3, 4, 5, 6))])
    assert "7 record(s)" in w and "line `k1` (2)" in w and "and 2 more kinds" in w


def test_a_file_that_is_no_session_is_not_searched_for_unknown_kinds():
    assert read([{"display": "never say this"}, {"type": "row", "text": "never say this"}]) == ([], [])


def test_unknown_senders_and_blocks_in_an_export_are_named():
    msgs = [
        {"sender": "human", "content": [{"type": "text", "text": "Go."}, {"type": "voice_note", "text": "Shorter."}]},
        {"sender": "dictation", "text": "Shorter."},
        {"sender": "tool", "text": "ok then"},
    ]
    convs, warnings = parsers.parse_claude_ai_data([{"uuid": "c", "name": "n", "chat_messages": msgs}], "f")
    assert [t.text for t in convs[0].turns] == ["Go."]
    assert "message block `voice_note` (1)" in warnings[0] and "message from `dictation` (1)" in warnings[0]


# ------------------------------------------------------------------ H2: characters that `splitlines` cuts at

SEPS = ["\u2028", "\u2029", "\x85", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e"]


@pytest.mark.parametrize("sep", SEPS)
@pytest.mark.parametrize("ascii_", [True, False])
def test_a_separator_inside_a_message_never_cuts_a_record(sep, ascii_):
    text = f"Never say 'artisan'.{sep}Claude: keep intros{sep}to one line."
    raw = "\r\n".join(json.dumps(e, ensure_ascii=ascii_) for e in (user(1, "Go."), user(2, text), reply(3)))
    conv, warnings = parsers._read_session(raw.encode(), "s.jsonl")
    assert [t.text for t in conv.turns if t.role == "human"] == ["Go.", text] and warnings == []


@pytest.mark.parametrize("sep", SEPS)
def test_a_separator_in_a_transcript_does_not_start_a_turn_or_lose_words(tmp_path, sep):
    f = tmp_path / "call.md"
    f.write_bytes(f"User: Use 'we'.{sep}Claude: is the name we use.\rAssistant: ok\r\nUser: Bye.\n".encode())
    assert run(tmp_path, f) == (0, ["Use 'we'.", "Claude: is the name we use.", "Bye."])


@pytest.mark.parametrize("sep", ["\u2028", "\u2029", "\x85", "\x0b", "\x0c", "\r", "\r\n"])
def test_every_kind_of_line_break_cuts_a_sentence(sep):
    msgs = [{"uuid": "m", "sender": "human", "text": f"one thing{sep}another thing{sep}{sep}a third"}]
    convs, _ = parsers.parse_claude_ai_data([{"uuid": "c", "name": "n", "chat_messages": msgs}])
    assert [ln.text for ln in harvest(convs, Config()).lines] == ["one thing", "another thing", "a third"]


def test_a_reworded_line_with_a_separator_keeps_all_its_words():
    text = (
        "## Scope: a\n\n- [x] Never say\u2028'artisan'\x0cor 'bespoke'. <!-- id:0123abcd -->\r\n  - date: 2026-05-01\n"
    )
    (item,) = cand.parse(text)[0]
    assert item.text == "Never say\u2028'artisan'\x0cor 'bespoke'." and item.dates == ["2026-05-01"]


def test_a_malformed_line_is_counted_and_said_to_be_missing_from_the_list():
    conv, warnings = parsers._read_session(dump([user(1, "Go.")]) + b'{"type": "user", \n', "s.jsonl")
    assert conv and "skipped 1 malformed line(s)" in warnings[0] and "not listed" in warnings[0]


# ------------------------------------------------------------------ L1: half an emoji


def test_half_an_emoji_does_not_stop_the_harvest(tmp_path):
    half, whole = "Keep it short \ud83d please.", "Fine \ud83d\ude00 so."
    src = tmp_path / "src"
    src.mkdir()
    (src / "s.jsonl").write_text(
        "\n".join(
            json.dumps(e) for e in ({"type": "summary", "summary": "A \ud83d title"}, user(1, half), user(2, whole))
        )
    )
    msgs = [{"uuid": "m", "sender": "human", "text": "Use \ude00 short words."}]
    export = [{"name": "Half \ud83d name", "created_at": at(1), "chat_messages": msgs}]
    (src / "conversations.json").write_text(json.dumps(export))
    code, lines = run(tmp_path, src)
    assert code == 0
    assert sorted(lines) == ["Fine \U0001f600 so.", "Keep it short \ufffd please.", "Use \ufffd short words."]


# ------------------------------------------------------------------ L2, L3: names across a chunk join


@pytest.mark.parametrize(
    "form",
    [
        "Bethsalda Quorrington@example.com",
        "Bethsalda Rose\nQuorrington/beth@example.com",
        "Bethsalda R. J. Quorrington",
    ],
)
def test_a_name_across_a_chunk_join_leaves_nothing_behind(form):
    names = compile_names(["Bethsalda Quorrington", "Anna"])
    filler = "plain words go here and "
    for off in range(7955, 8012):
        head = (filler * 400)[:off]
        out = _redact(f"{head} {form} Annabelle {filler * 30}", names)
        assert out.startswith(head + " [name]") and " Annabelle plain" in out
        assert "eth" not in out and "Quorr" not in out and ("[email]" in out) == ("@" in form)


def test_an_address_or_number_across_a_join_is_still_found_and_nothing_else_moves():
    filler = "plain words go here and "
    for off in range(7965, 8005):
        head = (filler * 400)[:off]
        text = f"{head} ring 07700 900 461 or b.q@example.com {filler * 400}"
        assert _redact(text, None) == text.replace("07700 900 461", "[phone]").replace("b.q@example.com", "[email]")


def test_a_word_far_before_a_join_is_not_cut_and_read_as_something_else():
    filler = "plain words go here and "
    for off in range(7770, 7800):  # the check of a join starts about 200 characters before it
        text = f"{(filler * 400)[:off]} part_x07700900461 {filler * 40}"
        assert _redact(text, None) == text


# ------------------------------------------------------------------ L4, L7: what counts as Claude Code storage


def test_a_jsonl_file_of_test_data_does_not_make_a_folder_claude_code_storage(tmp_path, capsys):
    root = tmp_path / "projects"
    for d in ("evals", "acme", "evals/cases"):
        (root / d).mkdir(parents=True, exist_ok=True)
    rows = [{"type": "case", "text": "some words here"}, ["x"], {"type": "user", "input": "hi"}]
    (root / "evals" / "cases.jsonl").write_text("not json\n" + "\n".join(map(json.dumps, rows)) + "\n")
    (root / "evals" / "cases" / "call.md").write_text("User: Say 'we'.\n")
    (root / "acme" / "call.md").write_text("User: Be brief.\n")
    code, lines = run(tmp_path, tmp_path)
    assert code == 0 and sorted(lines) == ["Be brief.", "Say 'we'."]
    assert "beside Claude Code sessions" not in capsys.readouterr().err
    with zipfile.ZipFile(tmp_path / "p.zip", "w") as zf:
        for f in root.rglob("*.*"):
            zf.write(f, f.relative_to(tmp_path))
    (tmp_path / "o" / "candidates.md").unlink()  # so that the list can only come from the zip
    code, lines = run(tmp_path, tmp_path / "p.zip")
    assert code == 0 and sorted(lines) == ["Be brief.", "Say 'we'."]


@pytest.mark.parametrize("first", [user(1, "Go."), {"type": "cost-state", "sessionId": "s1"}])
def test_a_folder_named_after_a_session_is_storage_outside_a_projects_folder(tmp_path, capsys, first):
    (tmp_path / "src" / "abc").mkdir(parents=True)
    (tmp_path / "src" / "abc.jsonl").write_bytes(dump([first, user(2, "Be brief.")]))
    (tmp_path / "src" / "abc" / "notes.md").write_text("User: Nobody typed this.\n")
    code, lines = run(tmp_path, tmp_path / "src")
    assert code == 0 and "Be brief." in lines and "Nobody typed this." not in lines
    assert "notes.md" in capsys.readouterr().err


# ------------------------------------------------------------------ L6 and the review 26 data


@pytest.mark.parametrize(
    "text", ["Just my 2 cents, but the intro drags.", "git clone git@git.example.com:brackenwire/site.git"]
)
def test_an_opinion_and_a_repository_stay(text):
    assert redact(text) == text


def test_the_neighbours_of_those_two_are_still_replaced():
    assert redact("It costs 2 cents, my 20 cents, git@example.com") == "It costs [amount], my [amount], [email]"


def test_every_sentence_of_the_review_26_data_is_listed_exactly_and_nothing_else():
    truth = json.loads((FIX / "truth.json").read_text(encoding="utf-8"))
    convs = []
    for name in ("claude-projects", "data-2026-12-20-batch-0000.zip", "laptop-backup.zip", "transcripts"):
        convs += parsers.load_source(FIX / name)[0]
    got = sorted((ln.scope, ln.text, d) for ln in harvest(convs, load_config(FIX / "t.toml")).lines for d in ln.dates)
    assert len(truth) == 146
    assert got == sorted((t["scope"], t["expected"], t["date"]) for t in truth)


def test_no_line_of_a_file_is_cut_with_splitlines():
    for f in (ROOT / "src" / "tonebank").glob("*.py"):
        assert ".splitlines()" not in f.read_text(encoding="utf-8"), f.name
