# Architecture

## Layers

1. **Skill protocol**: `SKILL.md` contains only portable teaching rules.
2. **References**: initialization, lesson loop, diagnosis, ledger lifecycle, source policy, visuals and evaluation.
3. **Scripts**: deterministic validation, state, ledger, handoff, canonical events and audits.
4. **Profile**: project-specific paths, retrieval, enums, labels and evaluation settings.
5. **Domain data**: materials, knowledge base, state, ledgers, handoff and events under `data_root`.

## Core invariants

- The Skill directory contains no domain knowledge or learner data.
- The core contains no absolute installation path or harness-specific log format.
- New users write canonical events directly; no adapter is required.
- Student-visible text excludes internal state and labels.
- Evidence is separated into source, learner and borrowed tracks.
- Recall-level answers cannot close a learner gap.

## Canonical events

`visible-turns.jsonl`:

```json
{"v":1,"type":"teacher_turn","text":"..."}
```

`tool-calls.jsonl`:

```json
{"v":1,"type":"tool_call","name":"Read","operation":"read","target":"...","ok":true}
```

The event writer appends one JSON object per line. Full tool results are not stored by default.

## Profile resolution

1. Explicit profile argument.
2. Project `.tutor/profile.json`.
3. Workspace-root `tutor-profile.json`.
4. Ask the user.

`project_root` locates the project context. `data_root` locates domain data and may be the project root or another user-approved directory.

## Extension points

- Retrieval tool and fallback command.
- Source kinds and page mapping.
- Diagnosis types and evidence markers.
- State levels and active states.
- Internal labels and evaluation terms.
- Visual triggers.
- Knowledge-base builder command.

Unknown enums fail validation instead of silently passing.
