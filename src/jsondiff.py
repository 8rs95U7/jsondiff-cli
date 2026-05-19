"""Structural comparison of JSON documents with dotted paths."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ADDED = "added"
REMOVED = "removed"
CHANGED = "changed"

Change = tuple[str, str, Any, Any]


def join_path(path: str, key: str) -> str:
    return f"{path}.{key}" if path else key


def index_path(path: str, index: int) -> str:
    return f"{path}[{index}]" if path else f"[{index}]"


def load_document(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def split_keys(raw: str | None) -> frozenset[str]:
    if not raw:
        return frozenset()
    return frozenset(part.strip() for part in raw.split(",") if part.strip())


def diff_values(
    left: Any,
    right: Any,
    path: str = "",
    ignore_keys: frozenset[str] = frozenset(),
    out: list[Change] | None = None,
) -> list[Change]:
    """Collect every structural change between two decoded documents."""
    if out is None:
        out = []
    if isinstance(left, dict) and isinstance(right, dict):
        for key in sorted(set(left) | set(right)):
            if key in ignore_keys:
                continue
            child = join_path(path, key)
            if key not in left:
                out.append((ADDED, child, None, right[key]))
            elif key not in right:
                out.append((REMOVED, child, left[key], None))
            else:
                diff_values(left[key], right[key], child, ignore_keys, out)
        return out
    if isinstance(left, list) and isinstance(right, list):
        for index in range(max(len(left), len(right))):
            child = index_path(path, index)
            if index >= len(left):
                out.append((ADDED, child, None, right[index]))
            elif index >= len(right):
                out.append((REMOVED, child, left[index], None))
            else:
                diff_values(left[index], right[index], child, ignore_keys, out)
        return out
    same_kind = isinstance(left, bool) == isinstance(right, bool)
    if not same_kind or left != right:
        out.append((CHANGED, path or "$", left, right))
    return out


def format_value(value: Any, limit: int = 60) -> str:
    text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    if len(text) > limit:
        return text[: limit - 3] + "..."
    return text
