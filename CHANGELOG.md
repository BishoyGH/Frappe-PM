# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-14

### Changed
- Replanned as simple agile project management on native ERPNext Project and Task. Added Agile Sprint and Agile Epic, backlog, board, issue quick-create, search, roadmap and five reports.

### Removed
- All parallel `PM *` doctypes, reports, portal, ERPNext sync, automation engine, budgets, resources, risks and portfolio features. `bench migrate` copies existing PM Project, Sprint, Epic and Task data into native doctypes first.

## Releasing

1. Move the `Unreleased` entries under a new `[x.y.z]` heading.
2. Bump `__version__` in `frappe_pm/__init__.py`: patch for fixes, minor for backwards compatible features, major for breaking changes (including patches that migrate data).
3. Tag the commit `vX.Y.Z` on `main`.
