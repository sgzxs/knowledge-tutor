# Porting Guide

## Requirements

A target harness needs:

- access to the copied `knowledge-tutor` directory;
- a project or data directory containing `.tutor/profile.json`;
- Python 3.10+ for validation and audit scripts;
- a retrieval tool, direct-file access or web permission configured in the profile.

No harness-specific log adapter is required for new users.

## Migration bundle

Copy:

```text
skills/knowledge-tutor/
.tutor/profile.json
.tutor/state/session-handoff.json
<state card and ledgers referenced by profile>
<materials or knowledge base referenced by profile>
```

Do not copy chat history unless the user explicitly wants it.

## Start in the target harness

1. Read `SKILL.md`.
2. Discover and validate the profile.
3. Read the state card and handoff.
4. Continue the pending question.
5. Write canonical events from the first new turn.

## Retrieval changes

If the target harness has a different retrieval tool, update only:

- `knowledge_base.retrieval_tool`;
- `knowledge_base.fallback_command`;
- `knowledge_base.builder_command`.

If retrieval is unavailable, use `direct_files` or `web` and state the source limitation.

## Cross-platform paths

Prefer relative paths. Use `data_root` for a user-approved external data directory. Rebuild indexes on the target platform when the index format or absolute paths are platform-specific.

## Verification

Run:

```bash
python scripts/validate_profile.py <profile> --check-paths
python scripts/state_check.py <profile>
python scripts/ledger_tally.py <profile>
python scripts/mode_audit.py <profile> --self-test
```

A port is complete only when the profile, state, handoff and event writer work in the target harness.
