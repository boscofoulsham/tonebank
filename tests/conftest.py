import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

EXAMPLES = ROOT / "examples"


@pytest.fixture
def examples():
    return EXAMPLES


def make_conv(uuid, name, turns, created="2026-03-01T10:00:00.000000Z", blocks=False):
    msgs = []
    for i, (who, text) in enumerate(turns):
        m = {"uuid": f"{uuid}-{i}", "sender": who, "created_at": created}
        if blocks:
            m["text"] = ""
            m["content"] = [{"type": "text", "text": text}]
        else:
            m["text"] = text
        msgs.append(m)
    return {"uuid": uuid, "name": name, "created_at": created, "chat_messages": msgs}


@pytest.fixture
def write_export(tmp_path):
    def _write(convs, name="conversations.json"):
        d = tmp_path / "export"
        d.mkdir(exist_ok=True)
        (d / name).write_text(json.dumps(convs), encoding="utf-8")
        return d

    return _write
