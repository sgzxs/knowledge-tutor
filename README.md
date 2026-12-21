# knowledge-tutor

一个面向教材、文档、代码库和课程资料的通用知识讲授 Skill。

它提供:

- 首次初始化:学习目标、资料、知识库与数据目录;
- 渐进讲解:核心问题串、术语渐进、一次一题;
- 学习诊断:复述级/迁移级证据与三轨记账;
- 来源治理:原始来源、推导、待核与引用规范;
- 可移植状态:profile、状态卡、三本台账与 session handoff;
- 统一事件日志与课堂/工具审计;
- 不依赖特定 harness 的核心脚本。

> [!IMPORTANT]
> 本仓库采用 MITNC-1.0。它是 source-available 自定义许可,不是 OSI 意义上的开源许可证。授权范围与排除对象以 [LICENSE](LICENSE) 为准。

## 目录

```text
skills/knowledge-tutor/   # 通用 Skill:协议、脚本、模板
examples/minimal/         # 可直接校验的最小项目
docs/                     # 架构、隐私、移植
.github/workflows/        # 跨平台 CI
```

Skill 目录只放协议、脚本和模板。领域知识、学习状态、原始资料和索引必须放在用户确认的工作区或 `data_root`,不得写入 Skill 安装目录。

## 安装

### Qoder

复制:

```text
skills/knowledge-tutor/
```

到用户级或项目级 Skill 目录,然后使用:

```text
/knowledge-tutor
```

### 其他 harness

复制整个 `skills/knowledge-tutor/` 目录,并让目标 harness:

1. 读取 `SKILL.md`;
2. 按相对路径读取 `references/`、`scripts/`、`assets/`;
3. 在项目中提供 `.tutor/profile.json`;
4. 能运行 Python 3.10+ 标准库脚本。

核心不依赖 Qoder 日志格式。新用户不需要兼容层。

## 首次使用

没有 profile 时,Skill 会询问:

1. 学什么、当前水平、目标;
2. 是否有电子资料;
3. 是否已有知识库;
4. 资料和状态放在哪里;
5. 没有知识库时是否建立;
6. 没有本地资料时是否允许联网检索。

对用户统一称“知识库”。只有用户主动询问技术实现时,才解释索引、检索或 RAG。

未经明确同意,不会上传、复制或索引资料。构建失败时回退到直接读取或联网检索。

## 最小项目

```bash
python skills/knowledge-tutor/scripts/validate_profile.py \
  examples/minimal/.tutor/profile.json --check-paths

python skills/knowledge-tutor/scripts/state_check.py \
  examples/minimal/.tutor/profile.json

python skills/knowledge-tutor/scripts/ledger_tally.py \
  examples/minimal/.tutor/profile.json
```

## 统一事件

Skill 自己写:

```text
.tutor/events/visible-turns.jsonl
.tutor/events/tool-calls.jsonl
```

审计脚本直接读取统一事件,不解析任何 harness 的原生日志。

```bash
python skills/knowledge-tutor/scripts/mode_audit.py \
  <profile> <visible-turns.jsonl>

python skills/knowledge-tutor/scripts/tool_audit.py \
  <tool-calls.jsonl> --budget 35
```

## 测试

```bash
python -m unittest discover -s skills/knowledge-tutor/scripts -p "test_*.py" -v
python skills/knowledge-tutor/scripts/lint_core.py skills/knowledge-tutor
```

## 数据与隐私

- 领域资料和学习状态只放在用户确认的 `data_root`;
- 默认不记录完整工具结果;
- 学生文本是否记录由 profile 控制;
- 仓库不应提交真实状态、事件、教材、索引或个人信息。

详见 [docs/privacy-and-data.md](docs/privacy-and-data.md)。

## 许可证

[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)。SPDX 自定义标识:`LicenseRef-MITNC-1.0`。

仓库附带 `robots.txt`,供自托管站点阻止列明的 Anthropic 爬虫；GitHub 托管页面不由 `robots.txt` 管理,授权边界以许可证原文为准。

许可证原文来源:[the-shop/mitnc](https://github.com/the-shop/mitnc)。本仓库仅替换版权行为 `knowledge-tutor contributors`,未改动其他条款。
