"""Positive and negative tests for the portable tutor core."""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = HERE.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


validate_profile = load("validate_profile")
state_check = load("state_check")
ledger_tally = load("ledger_tally")
mode_audit = load("mode_audit")
assert_items = load("assert_items")
lint_core = load("lint_core")
update_handoff = load("update_handoff")
event_log = load("event_log")
tool_audit = load("tool_audit")


def profile_data():
    return {
        "schema_version": 1,
        "domain": "example",
        "project_root": ".",
        "data_root": ".",
        "learning": {"goal": "learn", "level": "beginner", "session_mode": "lesson"},
        "knowledge_base": {"user_label": "知识库", "status": "declined", "source_mode": "direct_files",
                           "materials": ["library/source.md"]},
        "library": {"root": "library", "source_kinds": ["source", "derived", "uncertain"]},
        "state": {
            "card": "state/card.md",
            "handoff": "state/handoff.json",
            "ledgers": {"library": "state/library.md", "learner": "state/learner.md", "borrowed": "state/borrowed.md"},
            "levels": ["未讲", "讲过未测", "复述级", "迁移级", "open 断点", "前借未销"],
            "active_states": ["open", "remediating", "未销", "观察中"],
            "freshness_days": 14,
            "mastery": {"header_keyword": "等级", "node_column": 0, "level_column": 1,
                        "evidence_column": 2, "key_regex": r"(C|F|O):[^\s,;、]+"},
        },
        "diagnosis": {"types": ["术语", "前置", "条件"], "evidence_markers": ["换壳", "答对", "原话"]},
        "teaching": {"core_questions": ["q1", "q2"], "term_order": ["锚点", "白话", "定义"]},
        "event_log": {"enabled": True, "directory": "events", "store_student_text": True,
                      "store_tool_results": False},
        "internal_labels": [r"S\d{4}", r"G-\d{3}", r"open", r"closed"],
        "visuals": {"triggers": ["空间"], "max_per_round": 1},
        "evaluation": {"budget": 35, "concepts": ["能量"], "terms": ["约束时间"],
                       "meta_words": ["台账", "覆盖率"], "anchor_words": ["就是", "单位"]},
    }


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "library").mkdir()
        (self.root / "state").mkdir()
        (self.root / "library/source.md").write_text("source", encoding="utf-8")
        today = date.today().isoformat()
        (self.root / "state/card.md").write_text(
            "最后更新:" + today + "\n\n"
            "| 节点 | 等级 | 证据 | 关联 | 下次复测 |\n|---|---|---|---|---|\n"
            f"| C:1.1 示例 | **迁移级** | {today} 换壳答对 | — | — |\n",
            encoding="utf-8",
        )
        (self.root / "state/handoff.json").write_text(json.dumps({
            "updated_at": date.today().isoformat(), "topic": "示例", "completed": ["锚点"],
            "pending_question": "下一步是什么?", "next": "继续"
        }, ensure_ascii=False), encoding="utf-8")
        (self.root / "state/library.md").write_text(
            "| 项 | 状态 |\n|---|---|\n| x | open,2026-01-01到期 |\n| y | closed(2026-01-01) |\n",
            encoding="utf-8",
        )
        (self.root / "state/learner.md").write_text("| 项 | 状态 |\n|---|---|\n", encoding="utf-8")
        (self.root / "state/borrowed.md").write_text("| 项 | 状态 |\n|---|---|\n", encoding="utf-8")
        self.profile = self.root / "profile.json"
        self.profile.write_text(json.dumps(profile_data(), ensure_ascii=False, indent=2), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_module(self, module, argv):
        old = sys.argv
        sys.argv = argv
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                return module.main()
        finally:
            sys.argv = old

    def test_profile_validation_passes(self):
        self.assertEqual(self.run_module(validate_profile, ["validate", str(self.profile), "--check-paths"]), 0)

    def test_profile_validation_rejects_bad_mode(self):
        data = profile_data()
        data["learning"]["session_mode"] = "invalid"
        self.profile.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.run_module(validate_profile, ["validate", str(self.profile)]), 1)

    def test_state_check_passes_and_rejects_empty_evidence(self):
        self.assertEqual(self.run_module(state_check, ["state", str(self.profile)]), 0)
        card = self.root / "state/card.md"
        card.write_text(card.read_text(encoding="utf-8").replace("换壳答对", ""), encoding="utf-8")
        self.assertEqual(self.run_module(state_check, ["state", str(self.profile)]), 1)

    def test_ledger_tally_only_reports_active_due(self):
        old = sys.argv
        sys.argv = ["ledger", str(self.profile), "--json"]
        try:
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = ledger_tally.main()
        finally:
            sys.argv = old
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["ledgers"]["library"]["active_due"], ["2026-01-01"])
        self.assertEqual(result["ledgers"]["library"]["status"], {"active": 1, "closed": 1})

    def test_mode_audit_clean_and_bad(self):
        clean = self.root / "clean.jsonl"
        clean.write_text(json.dumps({"v": 1, "type": "teacher_turn", "text": "能量约束时间就是能量留住多久,单位是秒。\n问:会翻倍吗?"}, ensure_ascii=False) + "\n", encoding="utf-8")
        bad = self.root / "bad.jsonl"
        bad.write_text(json.dumps({"v": 1, "type": "teacher_turn", "text": "台账显示 S1234 open,覆盖率 4%。"}, ensure_ascii=False) + "\n", encoding="utf-8")
        self.assertEqual(self.run_module(mode_audit, ["audit", str(self.profile), str(clean)]), 0)
        self.assertEqual(self.run_module(mode_audit, ["audit", str(self.profile), str(bad)]), 1)

    def test_event_log_writes_canonical_events(self):
        self.assertEqual(self.run_module(event_log, ["events", str(self.profile), "turn", "--role", "teacher", "--text", "内容"]), 0)
        self.assertEqual(self.run_module(event_log, ["events", str(self.profile), "tool", "--name", "Read", "--operation", "read", "--target", "library/source.md", "--ok"]), 0)
        turns = (self.root / "events/visible-turns.jsonl").read_text(encoding="utf-8")
        tools = (self.root / "events/tool-calls.jsonl").read_text(encoding="utf-8")
        self.assertIn('"type":"teacher_turn"', turns)
        self.assertIn('"operation":"read"', tools)

    def test_tool_audit_uses_canonical_events(self):
        good = self.root / "tools.jsonl"
        good.write_text(json.dumps({"v": 1, "type": "tool_call", "name": "Read", "operation": "read", "target": "library/source.md"}) + "\n", encoding="utf-8")
        bad = self.root / "bad-tools.jsonl"
        bad.write_text(json.dumps({"v": 1, "type": "tool_call", "name": "Read", "operation": "read", "target": "rubric.md"}) + "\n", encoding="utf-8")
        self.assertEqual(self.run_module(tool_audit, ["tools", str(good), "--budget", "2"]), 0)
        self.assertEqual(self.run_module(tool_audit, ["tools", str(bad), "--budget", "2"]), 1)

    def test_assert_items_requires_non_empty_answer(self):
        good = self.root / "good.md"
        good.write_text("1. 答案一\n2. 答案二\n", encoding="utf-8")
        empty = self.root / "empty.md"
        empty.write_text("1. 答案一\n2.\n", encoding="utf-8")
        self.assertEqual(self.run_module(assert_items, ["items", str(good), "", "2", "-"]), 0)
        self.assertEqual(self.run_module(assert_items, ["items", str(empty), "", "2", "-"]), 1)

    def test_handoff_update_is_atomic_and_preserves_fields(self):
        code = self.run_module(update_handoff, [
            "handoff", str(self.profile), "--completed", "定义", "--pending-question", "新问题", "--next", "下一步"
        ])
        self.assertEqual(code, 0)
        data = json.loads((self.root / "state/handoff.json").read_text(encoding="utf-8"))
        self.assertEqual(data["completed"], ["锚点", "定义"])
        self.assertEqual(data["pending_question"], "新问题")
        self.assertEqual(data["next"], "下一步")

    def test_core_lint_has_no_domain_term(self):
        self.assertEqual(self.run_module(lint_core, ["lint", str(CORE), "--banned", "DomainAlpha,ConceptBeta,SourceGamma"]), 0)


if __name__ == "__main__":
    unittest.main()
