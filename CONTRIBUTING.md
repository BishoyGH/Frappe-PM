# Contributing

## Setup
```
bench get-app frappe_pm <path-or-url>
bench new-site dev.localhost --install-app frappe_pm
bench --site dev.localhost set-config allow_tests true
bench --site dev.localhost run-tests --app frappe_pm
```

## DocTypes are generated
DocType JSON is generated from `dev/specs/`. Edit the spec, run `python dev/dtgen.py`, and commit the result. CI fails if the two are out of sync.

## Checks (all run in CI)
- `ruff check .` and `ruff format --check .`
- `python dev/validate_doctypes.py`
- `python dev/check_translations.py`
- Unit tests (no site) and site tests on Frappe v15 and v16

## UI and translations
Use native Frappe Desk components. Wrap every user-facing string in `__()` (JS) or `_()` (Python/Jinja) and add it to the CSVs in `frappe_pm/translations/`. `python dev/gen_docs.py` regenerates the permission matrix.

## Pre-commit and releases
`pip install pre-commit && pre-commit install` runs ruff, prettier and the DocType sync check before each commit. Add every user-visible change to `CHANGELOG.md` under *Unreleased*; the release steps are at the bottom of that file.
