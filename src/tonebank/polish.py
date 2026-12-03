"""Optional --polish step: one Messages API call per skill to tighten rule wording.

API reference: https://docs.anthropic.com/en/api/messages (POST /v1/messages, headers x-api-key and
anthropic-version: 2023-06-01). Tested here only against a mocked HTTP layer, never the live API.

What is sent, exactly: the list of rule sentences of ONE skill (only rules that contain no email, URL, phone, amount or listed name), as JSON, and
a short fixed instruction. No conversation titles, examples, sources or file paths.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable

from .errors import UserError
from .redact import redact

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
SYSTEM = (
    "You tighten writing-style rules. You receive a JSON array of rule sentences. Return ONLY a JSON "
    "array of strings with exactly the same number of items, in the same order. Keep each rule's "
    "meaning, keep it imperative, keep quoted phrases exactly, and make it shorter or clearer where "
    "you can. Do not add rules or commentary."
)


def _post(payload: dict, api_key: str, timeout: float = 60.0) -> dict:
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": API_VERSION,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - fixed https URL
        return json.loads(resp.read().decode("utf-8"))


def parse_reply(reply: dict, expected: int) -> list[str] | None:
    """Pull a JSON array of `expected` non-empty strings out of a Messages API reply, else None."""
    try:
        text = "".join(b.get("text", "") for b in reply["content"] if b.get("type") == "text").strip()
    except (KeyError, TypeError, AttributeError):
        return None
    if text.startswith("```"):
        text = text.strip("`")
        text = text[4:] if text.lower().startswith("json") else text
        text = text.strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    if (
        not isinstance(data, list)
        or len(data) != expected
        or not all(isinstance(x, str) and x.strip() and len(x) <= 400 for x in data)
    ):
        return None
    return [" ".join(x.split()) for x in data]


def make_polisher(
    model: str,
    warn: Callable[[str], None],
    post: Callable[..., dict] | None = None,
    names: Iterable[str] = (),
) -> Callable[[str, list[str]], list[str]]:
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        raise UserError("--polish needs the ANTHROPIC_API_KEY environment variable")
    sender = post or _post

    def polish(skill_name: str, rules: list[str]) -> list[str]:
        # A rule that redaction would change (an email, a name, a number that looks like money) is
        # neither sent nor rewritten: polishing is permanent, and "[name]" would replace your value.
        safe = [i for i, r in enumerate(rules) if redact(r, names) == r]
        if len(safe) < len(rules):
            warn(
                f"polish: {len(rules) - len(safe)} rule(s) in {skill_name} contain a name, email, number or "
                "URL and were not sent; they keep your wording"
            )
        if not safe:
            return rules
        sent = [rules[i] for i in safe]
        payload = {
            "model": model,
            "max_tokens": 2000,
            "system": SYSTEM,
            "messages": [{"role": "user", "content": json.dumps(sent, ensure_ascii=False)}],
        }
        try:
            reply = sender(payload, key)
        except (urllib.error.URLError, OSError, ValueError) as e:
            warn(f"polish failed for {skill_name} ({e}); keeping your wording")
            return rules
        out = parse_reply(reply, len(sent))
        if out is None:
            warn(f"polish reply for {skill_name} was not a matching JSON array; keeping your wording")
            return rules
        result = list(rules)
        for i, text in zip(safe, out, strict=True):
            result[i] = text
        return result

    return polish
