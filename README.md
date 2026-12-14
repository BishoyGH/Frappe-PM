# Frappe PM

Simple agile project management inside ERPNext: backlog, sprints, board, epics, roadmap and five reports. Everything is stored in native ERPNext `Project` and `Task`; the app only adds Sprint, Epic and a few custom fields.

Direction and roadmap: [PLAN.md](PLAN.md). How to use it: [docs/user-manual.md](docs/user-manual.md).

## Install

```bash
bench get-app https://github.com/BishoyGH/Frappe-PM
bench --site your.site install-app frappe_pm
```

Requires ERPNext. Existing sites with the old parallel PM doctypes are migrated into native Project and Task by `bench migrate`.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md). CI runs ruff, an unused-code check and site tests on every code PR.

## License

MIT
