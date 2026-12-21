"""Lint the portable core for absolute paths and domain-specific terms."""
import stdio_utils  # noqa: F401
import argparse
import re
import sys
from pathlib import Path

ABSOLUTE = re.compile(r"(?<![A-Za-z])(?:[A-Za-z]:[\\/]|/Users/|/home/)")
HARNESS = re.compile(r"TO-STUDENT|tool_use|tool-use|toolUse|Qoder")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root")
    parser.add_argument("--banned", default="", help="逗号分隔的领域词")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    banned = [x.strip() for x in args.banned.split(",") if x.strip()]
    problems = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".md", ".py", ".json"}:
            continue
        if path.name == "lint_core.py" or path.name.startswith("test_"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in ABSOLUTE.finditer(text):
            problems.append(f"{path.relative_to(root)}:绝对路径 {match.group(0)}")
        for match in HARNESS.finditer(text):
            problems.append(f"{path.relative_to(root)}:harness专用格式 {match.group(0)}")
        for word in banned:
            if word in text:
                problems.append(f"{path.relative_to(root)}:领域词 {word}")
    for problem in problems:
        print("FAIL:", problem)
    print("PASS:核心无绝对路径或领域词" if not problems else f"FAIL:发现 {len(problems)} 个可移植性问题")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
