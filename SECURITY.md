# Security

## Data handling

The core does not upload data or build a knowledge base without user consent. Domain data stays under the configured `data_root`.

Event logs may contain student-visible text when enabled. Keep them out of public repositories and configure retention according to the sensitivity of the learning context.

## Reporting

Do not include real learner data, credentials or private materials in an issue. Provide:

- affected script or protocol;
- reproduction using synthetic data;
- expected and observed behavior;
- potential impact.

Maintainers should reproduce with a minimal fixture before changing code.

## Supported scope

Security review covers the portable core under `skills/knowledge-tutor/`. Harness-specific importers and external knowledge-base builders are responsible for their own data handling and permissions.
