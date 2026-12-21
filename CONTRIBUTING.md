# Contributing

## Core rules

- Keep domain knowledge, learner state and source materials out of `skills/knowledge-tutor/`.
- Do not add absolute installation paths or harness-specific log formats to the core.
- New users must use canonical events; compatibility importers belong outside the core.
- Keep `SKILL.md` concise and move detail into `references/`.
- Use Python standard library only for core scripts unless a dependency is explicitly justified.

## Before changing behavior

1. Add a positive and negative test.
2. Run the full test suite.
3. Run the core portability lint.
4. Validate the minimal example.
5. Update documentation and changelog.

## Tests

```bash
python -m unittest discover -s skills/knowledge-tutor/scripts -p "test_*.py" -v
python skills/knowledge-tutor/scripts/lint_core.py skills/knowledge-tutor
python skills/knowledge-tutor/scripts/validate_profile.py examples/minimal/.tutor/profile.json --check-paths
python skills/knowledge-tutor/scripts/state_check.py examples/minimal/.tutor/profile.json
python skills/knowledge-tutor/scripts/ledger_tally.py examples/minimal/.tutor/profile.json
```

## Data safety

Never commit real learner state, event logs, textbooks, indexes, credentials or personal profiles. Use synthetic fixtures only.

## License

Contributions are distributed under the repository license in `LICENSE`. Do not add third-party code without preserving its original license notices.
