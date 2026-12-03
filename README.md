# Frappe PM

Project management for the Frappe framework: projects, tasks, agile sprints and boards, time tracking, resources, budgets, reporting, portal and API.

The full planned scope (382 features, tiered MVP/P2/P3) is in [FEATURES.md](FEATURES.md); build status per feature is in [TASKS.md](TASKS.md).

## Install

```bash
bench get-app https://github.com/BishoyGH/Frappe-PM
bench --site your.site install-app frappe_pm
```

## Development

DocTypes are generated from compact specs in `dev/specs/`:

```bash
python dev/dtgen.py            # regenerate DocType JSON (never overwrites controllers)
python dev/validate_doctypes.py
ruff check . && ruff format --check .
bench --site your.site run-tests --app frappe_pm
```

CI (GitHub Actions) runs lint, DocType sync/validation, pure-Python unit tests and a site test matrix on Frappe v15 and v16, in parallel, with pip/yarn/bench caching and cancel-in-progress concurrency.

## Documentation

- [User manual](docs/user-manual.md)
- [Admin guide](docs/admin-guide.md)
- [Changelog](CHANGELOG.md)
- [Permission matrix](docs/permissions.md)
- [REST API](docs/api.md)
- [Contributing](CONTRIBUTING.md)

Seed translations (Arabic, Spanish, French, German) for the Desk scripts and client portal are in `frappe_pm/translations/`; native review is welcome.

## License

MIT
