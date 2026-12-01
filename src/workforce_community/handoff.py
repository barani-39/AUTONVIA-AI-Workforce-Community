"""Strict, provider-neutral agent handoff contract."""

import json


def validate_handoff(content: str, role: str) -> str:
    try:
        value = json.loads(content)
        if not isinstance(value, dict) or set(value) != {
            "role",
            "summary",
            "next_steps",
            "uncertainties",
            "disclosure",
        }:
            raise ValueError
        if value["role"] != role or not isinstance(value["summary"], str):
            raise ValueError
        if not 1 <= len(value["summary"]) <= 2000:
            raise ValueError
        if value["disclosure"] not in ("SIMULATED", "LIVE_UNVERIFIED"):
            raise ValueError
        for key in ("next_steps", "uncertainties"):
            items = value[key]
            if (
                not isinstance(items, list)
                or len(items) > 5
                or any(not isinstance(item, str) or not 1 <= len(item) <= 500 for item in items)
            ):
                raise ValueError
    except (ValueError, TypeError, KeyError):
        raise ValueError("Invalid agent handoff") from None
    return json.dumps(value, sort_keys=True, separators=(",", ":"))
