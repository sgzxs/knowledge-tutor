"""Profile-driven ledger tally and active due-date scan."""
import stdio_utils  # noqa: F401
import argparse
import json
import re
import sys
from collections import Counter
from datetime import date

from profile_utils import cells, load_profile, resolve, tables

DUE = re.compile(r"(\d{4}-\d{2}-\d{2})[^。\n]{0,8}?到期|到期[^。\n]{0,6}?(\d{4}-\d{2}-\d{2})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        profile_path, profile, root = load_profile(args.profile)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: profile 无法读取:{exc}")
        return 2

    active = tuple(s.lower() for s in profile["state"]["active_states"])
    report, errors = {}, []
    for name, value in profile["state"]["ledgers"].items():
        path = resolve(root, value)
        if not path.exists():
            errors.append(f"{name} 台账不存在:{path}")
            continue
        status = Counter()
        due = []
        for _head, _header, rows in tables(path.read_text(encoding="utf-8").replace("\r", "")):
            for line_no, row in rows:
                c = cells(row)
                if len(c) < 2:
                    continue
                state = c[-1].lstrip("*").lower()
                if state.startswith(("closed", "removed", "已销")):
                    status["closed"] += 1
                elif state.startswith(active):
                    status["active"] += 1
                    for match in DUE.finditer(row):
                        value_date = next(g for g in match.groups() if g)
                        due.append((date.fromisoformat(value_date), line_no + 1))
                else:
                    status["other"] += 1
        report[name] = {
            "path": str(path),
            "status": dict(status),
            "active_due": [d.isoformat() for d, _ in sorted(due)],
        }

    result = {"profile": str(profile_path), "ledgers": report, "errors": errors}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for name, item in report.items():
            print(f"{name}: {item['status']}")
            if item["active_due"]:
                print("  活跃到期:", ", ".join(item["active_due"]))
        for error in errors:
            print("FAIL:", error)
        print("PASS:台账计数完成" if not errors else f"FAIL:台账有 {len(errors)} 个错误")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
