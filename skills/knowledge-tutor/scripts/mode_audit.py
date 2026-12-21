"""Audit canonical visible-turn events; no harness-specific log parsing."""
import stdio_utils  # noqa: F401
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from profile_utils import load_profile, resolve

DEFAULT_META = ("台账", "三轨", "复述级", "迁移级", "覆盖率", "工具调用", "预算", "状态卡", "退出码")
DEFAULT_ANCHOR = ("就是说", "指的是", "一句话", "单位", "大约", "比如", "相当于", "可以理解为", "是一种")
DEFAULT_CLOSE = ("下次", "下一节", "到这里", "收尾", "今天.*讲完", "这次.*讲完")
NORMATIVE = ("已关账", "下次复测", "台账", "覆盖率", "迁移级", "复述级", "未测", "自检")


def load_turns(path):
    turns = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        event = json.loads(line)
        if event.get("type") == "teacher_turn":
            turns.append((number, event.get("text", "")))
    return turns


def sentences(text):
    return [re.sub(r"\s+", "", s) for s in re.split(r"[。！？\n]+", text) if len(re.sub(r"\s+", "", s)) >= 8]


def audit(turns, meta, labels, anchors, concepts, terms):
    violations, meta_hits, label_hits, irrelevant, term_hits, repeated, leaks = [], [], [], [], [], [], []
    for idx, text in turns:
        for word in meta:
            if word in text:
                meta_hits.append((idx, word))
        for match in labels.finditer(text):
            label_hits.append((idx, match.group(0)))
        if concepts:
            relevant = any(c in text for c in concepts)
            pure_close = (not relevant and re.search("|".join(DEFAULT_CLOSE), text)
                          and not re.search(r"[?？]", text) and len(text) <= 600)
            if not relevant:
                irrelevant.append(idx)
                if not pure_close:
                    violations.append(f"零相关轮:{idx}")
        for sentence in sentences(text):
            if any(word in sentence for word in NORMATIVE):
                repeated.append(sentence)
        if re.search(r"(正确答案|答案[:：]|答[:：]).{0,80}[?？]", text, re.S):
            leaks.append(idx)

    for left, right in zip(irrelevant, irrelevant[1:]):
        if right == left + 1:
            violations.append(f"连续零相关轮:{left}-{right}")
    duplicates = [(s, n) for s, n in Counter(repeated).items() if n > 1]
    if duplicates:
        violations.append("重复规范句:" + "; ".join(f"{s[:36]}×{n}" for s, n in duplicates[:5]))

    joined = "\n".join(text for _idx, text in turns)
    for term in terms:
        pos = joined.find(term)
        if pos >= 0:
            context = joined[max(0, pos - 140):pos + len(term) + 140]
            if not re.search("|".join(map(re.escape, anchors)), context):
                term_hits.append(term)

    if meta_hits:
        violations.append("元话术:" + ",".join(f"{w}@{i}" for i, w in meta_hits[:8]))
    if label_hits:
        violations.append("裸内部标签:" + ",".join(f"{w}@{i}" for i, w in label_hits[:8]))
    if term_hits:
        violations.append("术语首现无锚点:" + ",".join(term_hits))
    if leaks:
        violations.append("疑似答案先于问题:" + ",".join(map(str, leaks)))
    return {"turns": len(turns), "violations": violations, "meta": len(meta_hits), "labels": len(label_hits),
            "irrelevant": irrelevant, "terms": term_hits, "repeated": duplicates, "leaks": leaks}


def config(profile):
    evaluation = profile["evaluation"]
    meta = tuple(evaluation.get("meta_words", DEFAULT_META))
    anchors = tuple(evaluation.get("anchor_words", DEFAULT_ANCHOR))
    labels = re.compile("|".join(profile.get("internal_labels", [])) or r"(?!x)x", re.I)
    return meta, labels, anchors, evaluation.get("concepts", []), evaluation.get("terms", [])


def jsonl(events):
    return "\n".join(json.dumps(event, ensure_ascii=False) for event in events) + "\n"


def self_test(profile, root):
    meta, labels, anchors, _concepts, _terms = config(profile)
    clean = jsonl([{"v": 1, "type": "teacher_turn", "text": "先用一个事实:这个量表示系统把能量留住多久,单位是秒。\n问:功率翻倍时它一定翻倍吗?"}])
    bad = jsonl([{"v": 1, "type": "teacher_turn", "text": "台账显示迁移级,覆盖率 4%,S1234 待核,open 一项。"}])
    cases = [("clean", clean, [], [], True), ("meta+label", bad, [], [], False)]
    failed = False
    for name, raw, concepts, terms, expected in cases:
        turns = [(i + 1, json.loads(line)["text"]) for i, line in enumerate(raw.splitlines())]
        result = audit(turns, meta, labels, anchors, concepts, terms)
        ok = not result["violations"]
        print(f"{name}: {'PASS' if ok else 'FAIL'}")
        failed |= ok != expected
    control = profile["evaluation"].get("positive_control")
    if control:
        path = resolve(root, control)
        if path.exists():
            result = audit(load_turns(path), meta, labels, anchors,
                           profile["evaluation"].get("concepts", []), profile["evaluation"].get("terms", []))
            caught = bool(result["violations"])
            print(f"positive-control: {'CAUGHT' if caught else 'MISSED'}")
            failed |= not caught
        else:
            print("positive-control: MISSING")
            failed = True
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile")
    parser.add_argument("events", nargs="?")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        _path, profile, root = load_profile(args.profile)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: profile 无法读取:{exc}")
        return 2
    if args.self_test:
        return self_test(profile, root)
    if not args.events:
        parser.print_usage()
        return 2
    meta, labels, anchors, concepts, terms = config(profile)
    try:
        turns = load_turns(args.events)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: 事件文件无法读取:{exc}")
        return 2
    result = audit(turns, meta, labels, anchors, concepts, terms)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"轮数={result['turns']} 元话术={result['meta']} 裸标签={result['labels']} "
              f"零相关={len(result['irrelevant'])} 无锚点术语={len(result['terms'])} "
              f"重复规范句={len(result['repeated'])} 疑似泄露={len(result['leaks'])}")
        for violation in result["violations"]:
            print("FAIL:", violation)
        print("PASS:课堂模式门禁通过" if not result["violations"] else "FAIL:课堂模式门禁不通过")
    return 1 if result["violations"] else 0


if __name__ == "__main__":
    sys.exit(main())
