"""Small helpers shared by the services and the web UI."""

from __future__ import annotations

from typing import Any


def to_bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "true", "yes", "on")
