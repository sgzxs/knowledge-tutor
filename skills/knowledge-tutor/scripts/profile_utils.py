"""Shared helpers for profile-driven tutor scripts."""
import stdio_utils  # noqa: F401
import json
import re
from pathlib import Path

SPLIT = re.compile(r"(?<!\\)\|")


def load_profile(path):
    p = Path(path).resolve()
    data = json.loads(p.read_text(encoding="utf-8"))
    project_root = (p.parent / data.get("project_root", ".")).resolve()
    data_root_value = data.get("data_root")
    if data_root_value:
        data_root = Path(data_root_value)
        root = data_root if data_root.is_absolute() else (project_root / data_root).resolve()
    else:
        root = project_root
    return p, data, root


def resolve(root, value):
    p = Path(value)
    return p if p.is_absolute() else (root / p).resolve()


def cells(row):
    return [c.strip() for c in SPLIT.split(row.strip().strip("|"))]


def tables(text):
    lines = text.split("\n")
    out, i = [], 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            head, rows, j = i, [], i + 2
            while j < len(lines) and lines[j].startswith("|"):
                rows.append((j, lines[j]))
                j += 1
            out.append((head, lines[head], rows))
            i = j
        else:
            i += 1
    return out
