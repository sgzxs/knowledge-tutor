"""Append canonical tutor events to the profile data directory."""
import stdio_utils  # noqa: F401
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from profile_utils import load_profile, resolve


def append(path, event):
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n"
    fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o644)
    try:
        os.write(fd, line.encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile")
    sub = parser.add_subparsers(dest="command", required=True)
    turn = sub.add_parser("turn")
    turn.add_argument("--role", choices=["teacher", "student"], required=True)
    turn.add_argument("--text", required=True)
    tool = sub.add_parser("tool")
    tool.add_argument("--name", required=True)
    tool.add_argument("--operation", choices=["read", "write", "search", "execute"], required=True)
    tool.add_argument("--target", default="")
    tool.add_argument("--ok", action="store_true")
    args = parser.parse_args()
    try:
        _path, profile, root = load_profile(args.profile)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: profile 无法读取:{exc}")
        return 2
    config = profile["event_log"]
    if not config["enabled"]:
        print("SKIP:event_log 未启用")
        return 0
    directory = resolve(root, config["directory"])
    timestamp = datetime.now(timezone.utc).isoformat()
    if args.command == "turn":
        text = args.text
        if args.role == "student" and not config["store_student_text"]:
            text = ""
        event = {"v": 1, "type": f"{args.role}_turn", "text": text, "ts": timestamp}
        append(directory / "visible-turns.jsonl", event)
    else:
        event = {"v": 1, "type": "tool_call", "name": args.name, "operation": args.operation,
                 "target": args.target, "ok": bool(args.ok), "ts": timestamp}
        append(directory / "tool-calls.jsonl", event)
    print("PASS:事件已记录")
    return 0


if __name__ == "__main__":
    sys.exit(main())
