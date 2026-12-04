# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Optional ERPNext integration (off by default, needs the ERPNext app): pick a customer on a project, create a Sales Invoice from an issued PM Invoice and a Purchase Invoice from an approved expense. Without ERPNext the buttons are hidden and the API returns clear messages.
- Program rollups: a Program Rollup section on parent projects and a PM Program Rollup report showing the combined progress, hours and budget of all sub-projects, linked from the Portfolio workspace.
- Project depth: favourite projects with a My Favourites list filter, Clone Project with date shifting (tasks, phases and members), project phases with a task phase field, and parent projects (programs) with a sub-projects list and cycle protection.
- Task depth: blocked-by and blocking banners, linked tasks (relates to, duplicates, causes), move a task and its subtasks to another project, reopen with a required reason, and optional auto-completion of a parent when all subtasks are done.
- Change request approval workflow, default project templates with an Install Default Templates wizard action, holiday-list aware working-day math and time zone aware overdue checks. All MVP features are now done.
- Project Archive and Restore buttons, an Archived list indicator and a project Activity feed on the project form.
- Coloured priority pills in the task list and a priority indicator on the task form.
- Role-based workspaces: `PM My Work` for team members and `PM Portfolio` for managers, viewers and admins.
- Pre-commit configuration (ruff, prettier, hygiene hooks, DocType sync check).
- User manual and admin guide, including backup and restore guidance.
- Disabled round-robin Assignment Rule preset for new PM Tasks (`PM Task Round Robin`).

## [0.1.0]

### Added
- Projects, tasks, subtasks, dependencies, Kanban and Gantt views.
- Sprints, backlog planning, burndown and velocity.
- Time logs, timesheets with approval, utilization and variance reports.
- Task, timesheet and budget approval workflows.
- Notifications, watchers, preferences and email queue.
- Budgets with alerts, project health dashboard and reports.
- Client portal, roles and permissions, demo data generator.

## Releasing

1. Move the `Unreleased` entries under a new `[x.y.z]` heading.
2. Bump `__version__` in `frappe_pm/__init__.py`: patch for fixes, minor for backwards compatible features, major for breaking changes (including patches that migrate data).
3. Tag the commit `vX.Y.Z` on `main`.
