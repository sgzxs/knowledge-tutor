"""Atomically update the profile's session handoff file."""
import stdio_utils  # noqa: F401
import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from profile_utils import load_profile, resolve

REQUIRED = ("updated_at", "topic", "completed", "pending_question", "next")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile")
    parser.add_argument("--topic")
    parser.add_argument("--completed", action="append", default=[])
    parser.add_argument("--clear-completed", action="store_true")
    parser.add_argument("--pending-question")
    parser.add_argument("--next")
    parser.add_argument("--date", default=date.today().isoformat())
    args = parser.parse_args()
    try:
        _profile_path, profile, root = load_profile(args.profile)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: profile 无法读取:{exc}")
        return 2
    path = resolve(root, profile["state"]["handoff"])
    data = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, json.JSONDecodeError) as exc:
            print(f"FAIL: 交接文件无法解析:{exc}")
            return 1
    if args.topic is not None:
        data["topic"] = args.topic
    completed = [] if args.clear_completed else list(data.get("completed", []))
    for item in args.completed:
        if item not in completed:
            completed.append(item)
    data["completed"] = completed
    if args.pending_question is not None:
        data["pending_question"] = args.pending_question
    if args.next is not None:
        data["next"] = args.next
    data["updated_at"] = args.date
    missing = [key for key in REQUIRED if key not in data]
    if missing:
        print("FAIL: 交接文件缺少字段:" + ", ".join(missing))
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, path)
    print(f"PASS:交接文件已更新:{path}")
    print(f"topic={data['topic']}")
    print(f"completed={len(data['completed'])}")
    print(f"pending_question={data['pending_question']}")
    print(f"next={data['next']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
