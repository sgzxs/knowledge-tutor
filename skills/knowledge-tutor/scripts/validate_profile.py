"""Validate a knowledge-tutor profile without third-party dependencies."""
import stdio_utils  # noqa: F401
import argparse
import json
import re
import sys
from pathlib import Path

from profile_utils import load_profile, resolve

REQUIRED = (
    "schema_version", "domain", "project_root", "data_root", "learning", "knowledge_base",
    "library", "state", "diagnosis", "teaching", "event_log", "internal_labels", "visuals",
    "evaluation",
)
MODES = {"lesson", "pretest", "quiz", "review"}
KB_STATUS = {"existing", "build", "declined", "unavailable"}
SOURCE_MODES = {"knowledge_base", "direct_files", "web", "mixed"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile")
    parser.add_argument("--check-paths", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        profile_path, data, root = load_profile(args.profile)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: profile 无法读取:{exc}")
        return 2

    errors, warnings = [], []
    for key in REQUIRED:
        if key not in data:
            errors.append(f"缺少顶层字段:{key}")
    if data.get("schema_version") != 1:
        errors.append("schema_version 必须为 1")
    if not isinstance(data.get("domain"), str) or not data.get("domain"):
        errors.append("domain 必须是非空字符串")

    learning = data.get("learning", {})
    if learning.get("session_mode") not in MODES:
        errors.append(f"learning.session_mode 必须是 {sorted(MODES)}")
    if not learning.get("goal"):
        warnings.append("learning.goal 为空")
    if not learning.get("level"):
        warnings.append("learning.level 为空")

    kb = data.get("knowledge_base", {})
    if kb.get("status") not in KB_STATUS:
        errors.append(f"knowledge_base.status 必须是 {sorted(KB_STATUS)}")
    if kb.get("source_mode") not in SOURCE_MODES:
        errors.append(f"knowledge_base.source_mode 必须是 {sorted(SOURCE_MODES)}")
    if kb.get("source_mode") == "knowledge_base" and not kb.get("retrieval_tool"):
        errors.append("knowledge_base 模式必须提供 retrieval_tool")
    if kb.get("source_mode") == "direct_files" and not kb.get("materials"):
        warnings.append("direct_files 模式未列 materials")
    if kb.get("source_mode") == "knowledge_base" and kb.get("status") == "build" and not kb.get("builder_command"):
        warnings.append("构建知识库时未提供 builder_command")

    library = data.get("library", {})
    if not library.get("root"):
        errors.append("library.root 不能为空")
    if not library.get("source_kinds"):
        errors.append("library.source_kinds 至少一项")

    state = data.get("state", {})
    for key in ("card", "handoff", "levels", "active_states"):
        if not state.get(key):
            errors.append(f"state.{key} 不能为空")
    ledgers = state.get("ledgers", {})
    for key in ("library", "learner", "borrowed"):
        if not ledgers.get(key):
            errors.append(f"state.ledgers.{key} 不能为空")
    if not isinstance(state.get("freshness_days", 14), int) or state.get("freshness_days", 14) < 1:
        errors.append("state.freshness_days 必须是正整数")
    mastery = state.get("mastery", {})
    if mastery.get("key_regex"):
        try:
            re.compile(mastery["key_regex"])
        except re.error as exc:
            errors.append(f"state.mastery.key_regex 无效:{exc}")

    diagnosis = data.get("diagnosis", {})
    if not diagnosis.get("types"):
        errors.append("diagnosis.types 至少一项")

    teaching = data.get("teaching", {})
    questions = teaching.get("core_questions", [])
    if not 2 <= len(questions) <= 4:
        errors.append("teaching.core_questions 必须 2–4 项")
    if len(teaching.get("term_order", [])) < 2:
        errors.append("teaching.term_order 至少两项")

    event_log = data.get("event_log", {})
    for key in ("enabled", "directory", "store_student_text", "store_tool_results"):
        if key not in event_log:
            errors.append(f"event_log.{key} 缺失")
    if event_log.get("store_tool_results"):
        warnings.append("event_log.store_tool_results=true 可能记录敏感或大体积内容")

    for pattern in data.get("internal_labels", []):
        try:
            re.compile(pattern)
        except re.error as exc:
            errors.append(f"internal_labels 正则无效:{pattern}:{exc}")

    visuals = data.get("visuals", {})
    if "triggers" not in visuals:
        errors.append("visuals.triggers 缺失")
    evaluation = data.get("evaluation", {})
    if not isinstance(evaluation.get("budget"), int) or evaluation.get("budget", 0) < 1:
        errors.append("evaluation.budget 必须是正整数")

    if args.check_paths:
        paths = {"library.root": library.get("root"), "state.card": state.get("card"),
                 "state.handoff": state.get("handoff")}
        paths.update({f"state.ledgers.{k}": v for k, v in ledgers.items()})
        for name, value in paths.items():
            if value and not resolve(root, value).exists():
                errors.append(f"路径不存在:{name}={value}")
        if kb.get("path") and not resolve(root, kb["path"]).exists():
            errors.append(f"知识库路径不存在:{kb['path']}")
        for item in kb.get("materials", []):
            if not resolve(root, item).exists():
                warnings.append(f"材料路径不存在:{item}")

    result = {"profile": str(profile_path), "project_root": str(root), "errors": errors, "warnings": warnings}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"profile={profile_path}")
        print(f"data_root={root}")
        for warning in warnings:
            print("WARN:", warning)
        for error in errors:
            print("FAIL:", error)
        print("PASS:profile 有效" if not errors else f"FAIL:profile 有 {len(errors)} 个错误")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
