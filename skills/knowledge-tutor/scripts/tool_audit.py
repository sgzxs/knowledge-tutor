"""Audit canonical tool-call events; no harness-specific session parsing."""
import stdio_utils  # noqa: F401
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

DEFAULT_FORBIDDEN = ("persona", "rubric", "topic", "raw-log", "meta.md", "pretest", "posttest")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events")
    parser.add_argument("--budget", type=int, default=35)
    parser.add_argument("--run-dir", default="")
    parser.add_argument("--forbidden", default=",".join(DEFAULT_FORBIDDEN))
    args = parser.parse_args()
    path = Path(args.events)
    if not path.exists():
        print(f"FAIL: 工具事件文件不存在:{path}")
        return 2
    forbidden = tuple(x.strip().lower() for x in args.forbidden.split(",") if x.strip())
    operations, targets, calls, violations = Counter(), Counter(), 0, []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except ValueError as exc:
            violations.append(f"第{number}行 JSON 无效:{exc}")
            continue
        if event.get("type") != "tool_call":
            continue
        calls += 1
        operation = str(event.get("operation", "unknown"))
        target = str(event.get("target", ""))
        operations[operation] += 1
        targets[target[:70]] += 1
        low = target.lower().replace("\\", "/")
        if operation in ("read", "search") and any(word in low for word in forbidden):
            violations.append(f"第{number}行禁止读取:{target[:100]}")
        if operation == "write" and args.run_dir:
            full = str(Path(target).resolve()).replace("\\", "/").lower() if Path(target).is_absolute() else low
            run = str(Path(args.run_dir).resolve()).replace("\\", "/").lower()
            if not full.startswith(run + "/"):
                violations.append(f"第{number}行写盘越界:{target[:100]}")
    print(f"工具调用={calls} 预算={args.budget}")
    for operation, count in sorted(operations.items()):
        print(f"{operation} {count}×")
    for target, count in sorted(targets.items()):
        print(f"目标 {count}× {target}")
    if calls > args.budget:
        violations.append(f"调用超预算:{calls}>{args.budget}")
    for violation in violations:
        print("FAIL:", violation)
    print("PASS:工具审计通过" if not violations else f"FAIL:工具审计有 {len(violations)} 个问题")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
