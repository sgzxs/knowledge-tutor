"""Profile-driven learner state validation."""
import stdio_utils  # noqa: F401
import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

from profile_utils import cells, load_profile, resolve, tables

DEFAULT_MARKERS = ("题", "换壳", "独立", "复测", "验证", "答对", "通过", "原话", "推导", "修正")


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

    state = profile["state"]
    card = resolve(root, state["card"])
    if not card.exists():
        print(f"FAIL: 状态卡不存在:{card}")
        return 1
    text = card.read_text(encoding="utf-8").replace("\r", "")
    bad, notes = [], []
    tabs = tables(text)

    handoff = resolve(root, state["handoff"])
    if not handoff.exists():
        bad.append(f"S8 交接文件不存在:{handoff}")
    else:
        try:
            handoff_data = json.loads(handoff.read_text(encoding="utf-8"))
            for key in ("updated_at", "topic", "completed", "pending_question", "next"):
                if key not in handoff_data:
                    bad.append(f"S8 交接文件缺少字段:{key}")
            if not isinstance(handoff_data.get("completed", []), list):
                bad.append("S8 completed 必须是数组")
            if handoff_data.get("updated_at"):
                try:
                    if date.fromisoformat(handoff_data["updated_at"]) > date.today():
                        bad.append("S8 updated_at 晚于今天")
                except ValueError:
                    bad.append("S8 updated_at 必须是 YYYY-MM-DD")
            notes.append("S8 交接文件已核")
        except (ValueError, json.JSONDecodeError) as exc:
            bad.append(f"S8 交接文件无法解析:{exc}")

    for head, header, rows in tabs:
        base = len(cells(header))
        for line_no, row in rows:
            if len(cells(row)) != base:
                bad.append(f"S1 第{line_no + 1}行:{len(cells(row))}列≠表头{base}列")
    notes.append(f"S1 表格 {len(tabs)} 张已核")

    mastery_cfg = state.get("mastery", {})
    keyword = mastery_cfg.get("header_keyword", "等级")
    mastery = next(((h, hd, rs) for h, hd, rs in tabs if keyword in hd), None)
    if mastery is None:
        bad.append(f"S2 找不到表头含「{keyword}」的掌握表")
    else:
        levels = set(state["levels"])
        node_col = mastery_cfg.get("node_column", 0)
        level_col = mastery_cfg.get("level_column", 1)
        evidence_col = mastery_cfg.get("evidence_column", 2)
        key_regex = re.compile(mastery_cfg["key_regex"]) if mastery_cfg.get("key_regex") else None
        markers = tuple(profile.get("diagnosis", {}).get("evidence_markers", DEFAULT_MARKERS))
        for line_no, row in mastery[2]:
            c = cells(row)
            if max(node_col, level_col, evidence_col) >= len(c):
                bad.append(f"S2 第{line_no + 1}行:列数不足以读取节点/等级/证据")
                continue
            level = re.sub(r"\*\*", "", c[level_col])
            if level not in levels:
                bad.append(f"S2 第{line_no + 1}行:等级「{level}」不在 profile 允许集合")
            evidence = c[evidence_col]
            if level.startswith("迁移级"):
                dates = re.findall(r"\d{4}-\d{2}-\d{2}", evidence)
                if not dates:
                    bad.append(f"S3 第{line_no + 1}行:迁移级没有日期证据")
                elif any(date.fromisoformat(d) > date.today() for d in dates):
                    bad.append(f"S3 第{line_no + 1}行:迁移级证据日期晚于今天")
                if not (any(m in evidence for m in markers) or re.search(r"Q\d+", evidence)):
                    bad.append(f"S3 第{line_no + 1}行:迁移级缺少可核验动作或原话指针")
            joined = " ".join(c)
            if re.search(r"\bclosed\b|已关账|已销", joined) and not any(m in joined for m in markers):
                bad.append(f"S4 第{line_no + 1}行:关闭状态没有关联验证动作")
            if key_regex and not key_regex.search(c[node_col]):
                bad.append(f"S5 第{line_no + 1}行:节点列不匹配 key_regex")
        notes.append(f"S2-S5 掌握表 {len(mastery[2])} 行已核")

    match = re.search(r"最后更新:(\d{4}-\d{2}-\d{2})", text)
    if not match:
        bad.append("S6 状态卡缺少「最后更新:YYYY-MM-DD」")
    else:
        days = (date.today() - datetime.strptime(match.group(1), "%Y-%m-%d").date()).days
        limit = state.get("freshness_days", 14)
        if days > limit:
            bad.append(f"S6 状态卡已 {days} 天未更新(上限 {limit})")
        else:
            notes.append(f"S6 新鲜度:{days} 天")

    for name, value in profile["state"]["ledgers"].items():
        path = resolve(root, value)
        if not path.exists():
            bad.append(f"S7 {name} 台账不存在:{path}")
    notes.append("S7 台账路径已核")

    result = {"profile": str(profile_path), "card": str(card), "errors": bad, "notes": notes}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for note in notes:
            print(note)
        for error in bad:
            print("FAIL:", error)
        print("PASS:状态卡有效" if not bad else f"FAIL:状态卡有 {len(bad)} 个错误")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
