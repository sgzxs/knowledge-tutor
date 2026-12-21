#!/usr/bin/env python3
"""Check answer-sheet item coverage; every answered item must contain text."""
import stdio_utils  # noqa: F401
import re
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 5:
        print(__doc__)
        return 2
    path, prefix, count, missing = sys.argv[1:5]
    total = int(count)
    declared = set() if missing == "-" else {int(x) for x in re.split(r"[,\s]+", missing.lstrip(prefix).strip()) if x}
    full = set(range(1, total + 1))
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    pattern = re.compile(rf"^\s*\**{re.escape(prefix)}\s*(\d+)", re.M)
    matches = list(pattern.finditer(text))
    answered, empty = set(), set()
    for index, match in enumerate(matches):
        number = int(match.group(1))
        if number not in full:
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[match.end():end]
        if re.sub(r"[\s*_`#>\-\.。:：]", "", body):
            answered.add(number)
        else:
            empty.add(number)
    problems = []
    if answered & declared:
        problems.append(f"声明缺测但已有答案:{sorted(answered & declared)}")
    if declared - full:
        problems.append(f"缺测题号越界:{sorted(declared - full)}")
    if full - (answered | declared):
        problems.append(f"既无答案也未声明缺测:{sorted(full - (answered | declared))}")
    if empty - declared:
        problems.append(f"有题号但答案为空:{sorted(empty - declared)}")
    print(f"{prefix}1..{total}: answered={sorted(answered)} empty={sorted(empty)} missing={sorted(declared)}")
    for problem in problems:
        print("FAIL:", problem)
    print("PASS:题号完整且答案非空" if not problems else "FAIL:答卷题号检查不通过")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
