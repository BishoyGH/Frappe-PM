# Contributing

## Setup
```
bench get-app frappe_pm <path-or-url>
bench new-site dev.localhost --install-app frappe_pm
bench --site dev.localhost set-config allow_tests true
bench --site dev.localhost run-tests --app frappe_pm
```

## Checks (all run in CI)
- `ruff check .` and `ruff format --check .`
- `vulture` (unused code). Do not add code that nothing references; delete it instead.
- Site tests on Frappe v15.

## Rules
Extend native ERPNext (custom fields, hooks, doctypes that link to native ones); never copy native data. Use native Frappe Desk components and wrap user-facing strings in `__()` / `_()`.

## Releases
Add every user-visible change to `CHANGELOG.md` under *Unreleased*; release steps are at the bottom of that file.
