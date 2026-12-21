# Privacy and Data Layout

## Data belongs outside the Skill

The Skill installation directory contains only protocol, scripts and templates. It must not contain:

- learner state;
- domain knowledge;
- source materials;
- retrieval indexes;
- event logs;
- personal profiles.

All domain data lives under a user-approved `data_root`.

## Consent boundaries

The Skill must not upload, copy or index materials without explicit consent. A knowledge-base build must use a user-visible data directory and a configured builder.

## Event logging

`event_log` controls:

- `enabled`;
- `directory`;
- `store_student_text`;
- `store_tool_results`;
- optional `retention_days`.

Default policy:

- teacher-visible turns are recorded;
- student text may be disabled;
- full tool results are not recorded;
- events remain under `data_root`.

## Repository hygiene

Do not commit:

- `.tutor/state/`;
- `.tutor/events/`;
- local profiles;
- knowledge bases or indexes;
- textbooks, papers or PDFs;
- evaluation runs containing real learner text;
- credentials or environment files.

Use synthetic fixtures under `examples/` for tests.

## Deletion and retention

The profile may define retention days. Implementations should delete expired event files only inside the configured event directory and must not touch source materials or state ledgers.
