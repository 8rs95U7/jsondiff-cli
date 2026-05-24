"""Structural comparison of JSON documents with dotted paths."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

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


def render_text(changes: Sequence[Change], limit: int = 60) -> str:
    lines = []
    for kind, path, before, after in changes:
        if kind == ADDED:
            lines.append(f"+ {path} = {format_value(after, limit)}")
        elif kind == REMOVED:
            lines.append(f"- {path} = {format_value(before, limit)}")
        else:
            lines.append(
                f"~ {path}: {format_value(before, limit)} -> {format_value(after, limit)}"
            )
    if not lines:
        return "no structural differences\n"
    return "\n".join(lines) + "\n"


def render_json(changes: Sequence[Change]) -> str:
    payload = [
        {"kind": kind, "path": path, "before": before, "after": after}
        for kind, path, before, after in changes
    ]
    return json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jsondiff",
        description="Compare two JSON documents by structure.",
    )
    parser.add_argument("left", type=Path, help="baseline document")
    parser.add_argument("right", type=Path, help="candidate document")
    parser.add_argument(
        "--ignore-keys",
        default="",
        help="comma separated keys skipped at any depth",
    )
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--max-value", type=int, default=60)
    return parser


def run(argv: Sequence[str] | None = None, stdout=None, stderr=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    stdout = stdout or sys.stdout
    stderr = stderr or sys.stderr
    if args.max_value < 8:
        print("max-value must be at least 8", file=stderr)
        return 2
    try:
        left = load_document(args.left)
        right = load_document(args.right)
    except OSError as exc:
        print(f"cannot read input: {exc}", file=stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"invalid json: {exc}", file=stderr)
        return 2
    changes = diff_values(left, right, "", split_keys(args.ignore_keys))
    if args.format == "json":
        stdout.write(render_json(changes))
    else:
        stdout.write(render_text(changes, args.max_value))
    return 1 if changes else 0


def main(argv: Sequence[str] | None = None) -> int:
    return run(argv)


if __name__ == "__main__":
    raise SystemExit(main())
