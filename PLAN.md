# Frappe PM: Replan (agile project management on native ERPNext)

Status: approved direction from Bishoy, 2026-12-13. This file replaces the old feature-count roadmap. `TASKS.md` and `FEATURES.md` are frozen (history only, no more updates).

## 1. Vision

A simple, intuitive agile project management app that lives inside ERPNext. Users plan a backlog, run sprints, work on a board, and track bugs and epics. All data sits in native ERPNext doctypes (Project, Task, Issue, Timesheet, User, Employee, Holiday List). The app only adds what agile teams need and ERPNext lacks: Sprint, Epic, Board, Backlog ranking, Saved filters.

Rule of thumb: **if ERPNext has a doctype for it, use it. If it is not core agile work management, cut it.**

## 2. Audit (what exists today)

~50 `PM *` doctypes, 34 script reports, 3 workspaces, 1 page, portal, ERPNext sync, demo data. Core problem: parallel copies of native data (PM Project, PM Task, PM Time Log, PM Timesheet, PM Issue, PM Team, PM Holiday List), so users would enter work twice and ERPNext reports never see it. About two thirds of the 382 features are PMO/portfolio/finance, not core agile work.

## 3. Disposition table

| Area (current) | Verdict | Replacement / note |
|---|---|---|
| PM Project, Project Member, Project Type, Favourite | REPLACE-WITH-NATIVE | ERPNext `Project` + custom fields (key e.g. `PRJ`, project lead, default board). Native Project Type, user table. |
| PM Task (+ checklist, links, dependency) | REPLACE-WITH-NATIVE | ERPNext `Task` + custom fields: issue type, story points, sprint, epic, rank. Native `depends_on` for blocks, `parent_task` for sub-tasks. Drop checklist and generic links. |
| PM Issue, Bug triage | REPLACE-WITH-NATIVE | Bugs are Task with issue type Bug. Native `Issue` stays for customer support, not touched. |
| PM Time Log, PM Timesheet, approvals, utilization | REPLACE-WITH-NATIVE | Native `Timesheet` + "Log work" button on Task. Cut approval flow, use native. |
| PM Sprint | KEEP (new on native) | Sprint doctype linked to Project: goal, dates, state (Planned/Active/Closed). Start/complete actions, carry over unfinished. |
| PM Epic | KEEP (new on native) | Epic doctype linked to Project, Tasks link to it. Progress = done points / total. |
| Sprint planning page | SIMPLIFY | Backlog with drag to sprint, rank, points total vs. capacity (just a number). |
| Board (kanban, swimlanes, WIP) | SIMPLIFY | One board per project: columns = Task status; drag and drop; filter by assignee/epic/type. Drop swimlane report; keep WIP limit as optional column number. |
| Workflows | SIMPLIFY | Native Frappe Workflow on Task, shipped default (To Do, In Progress, In Review, Done). No custom automation engine. |
| Saved views | SIMPLIFY | Native list filters + saved filters, "My open issues", "Created by me" presets. JQL-like search bar = native filter + quick text search. |
| Roadmap | SIMPLIFY | Epic timeline (native Gantt view on Epic or Task). |
| Reports | SIMPLIFY | Keep 5: Sprint burndown, Sprint report, Velocity, Created vs resolved, Workload by user. Rest CUT. |
| Notifications, mentions, watchers | SIMPLIFY | Native Notification + `_assign` + `_comments`. Add only Watch toggle. |
| Releases / versions | KEEP late | Simple Release doctype (fix version), P2 only. |
| Retrospectives, Meeting notes, Decisions, Announcements | CUT | Use ERPNext Note / Frappe Wiki. |
| Budget, Budget lines, Expense claim, Rate card, Invoice, Profitability, Earned value | CUT | Native Project costing, Sales Invoice, Expense Claim. |
| Resource allocation, profiles, skills, capacity, over-allocation | CUT | Not agile core. |
| Risks, Stakeholders, Change requests, Baselines, Phases, Milestones, Status updates | CUT | Not agile core (Milestone = Epic or Release). |
| Portfolio, Program rollup, Portfolio workspace, Executive summary | CUT | Not agile core. |
| Client portal | CUT | Revisit only after v1. |
| ERPNext integration module (`erpnext.py`) | CUT | Obsolete: we run on ERPNext natively. |
| Automation rules, Templates, Clone project, Demo data | SIMPLIFY | Keep demo data (needed for screenshots) rewritten on native doctypes. Cut rest. |
| PM Settings, Roles (PM Admin etc.) | SIMPLIFY | Use native roles: Projects Manager, Projects User. Settings only for story point scale. |
| CI (lint, tests, screenshots) | KEEP | Must stay green and fast. |

## 4. Roadmap (fixed order, one small PR each, branched from main, auto-merge when CI is green)

Each PR: under ~600 changed lines (deletion PRs excepted), tests, CI screenshot of the real running app, no PR starts before the previous is merged.

| # | PR | Acceptance criteria |
|---|---|---|
| 0 | **Docs: this plan** | PLAN.md merged; README points to it; TASKS.md/FEATURES.md marked frozen. |
| 1 | **Native foundation** | App installs on ERPNext. Custom fields on Project (key, lead) and Task (issue type, points, sprint, epic, rank) via fixtures/patch. Workspace "Projects" with one entry point. Install test passes in CI. |
| 2 | **Sprint + Epic doctypes** | Create sprint and epic linked to native Project. Task form shows sprint/epic links. Unit tests for sprint state. |
| 3 | **Backlog + sprint planning** | Backlog page lists project Tasks by rank, drag to reorder and into a sprint, points totals. Start and complete sprint (unfinished tasks go to next sprint or backlog). |
| 4 | **Board** | Per project kanban on Task status; drag changes status; filters assignee/epic/type; active sprint default. Default workflow shipped. |
| 5 | **Issue quick-create and detail** | Global "Create" button (type, summary, assignee, sprint) in two clicks. Task view with comments, sub-tasks, log work (native Timesheet), watchers. |
| 6 | **Search and filters** | Quick search bar, preset filters (My open, Recently created, Unassigned), saved filters per user. |
| 7 | **Reports (5)** | Burndown, sprint report, velocity, created vs resolved, workload. Dashboard on project page. |
| 8 | **Roadmap** | Epic timeline view with progress. |
| 9 | **Cleanup A: remove parallel doctypes** | Delete PM Project/Task/Time Log/Timesheet/Issue and all CUT modules, reports, portal, ERPNext sync, demo of cut features. Migration patch moves existing PM Task data into Task. CI green, LOC down by more than 60%. |
| 10 | **Release/versions, demo data, docs** | Optional fix version; demo data on native doctypes; user manual (one page). |

Do cleanup (#9) only after #1-#5 prove the native flow, so main never loses working features without a replacement. Anything beyond #10 needs a new written justification.

## 8. Must-have tracks (added 2026-12-13)

**A. CI saves GitHub minutes** (new PR 1, before everything else, since every later PR pays this bill)
- `paths-ignore` for `**.md`, `docs/**`: docs-only PRs run nothing heavy.
- Path filters: site tests and screenshots only when `frappe_pm/**`, `pyproject.toml` or workflows change.
- Site tests on ONE Frappe version (v15) per PR; the v16 matrix runs only on `main` and nightly.
- Screenshots job runs only on PRs that touch UI files, or on a `screenshots` label; reuse the site-test bench via cache instead of a second full install.
- Cache pip, node and the bench (`actions/cache`), keep `concurrency` with cancel-in-progress, timeouts of 15 min or less, lint and unit first so failures end the run early.
- Done when: a docs-only PR uses under 1 runner minute, a typical code PR under 12 minutes total (today: 2 site jobs plus screenshots at up to 40 min each).

**B. Extend ERPNext, never fork it**: only custom fields, hooks and new doctypes that link to native ones. No copies of native data. Install/uninstall must leave ERPNext untouched.

**C. Repo cleaning**: remove `TASKS.md`, `FEATURES.md`, `dev/` generators and `docs/` pages for cut features; one short README, one `docs/user-manual.md`; no generated or stale files; CHANGELOG kept short.

**D. Retire dead code**: PR 9 deletes everything in the CUT rows plus unused helpers, translations, patches, workspaces, number cards and tests of removed doctypes. Gate: `ruff` plus a vulture-style unused check in CI, and a rule that every PR must not add unreferenced code.

Revised order: 0 plan, **1 CI minutes (A)**, 2 native foundation, 3 Sprint+Epic, 4 Backlog, 5 Board, 6 Issue UX, 7 Search, 8 Reports, 9 Roadmap, 10 Cleanup+dead code (C, D), 11 Release/docs. The table in section 4 keeps its content; read numbers shifted by one after PR 0.

## 5. UX principles

1. Frappe UI look only (Inter, tokens, Helpdesk/CRM style); no custom off-brand CSS.
2. Create an issue in at most 2 clicks; move it in 1 drag.
3. One home: Projects workspace opens straight to the active sprint board.
4. Progressive disclosure: forms show 5 fields by default, rest under "More".
5. Every list has sensible default filters and keyboard search.
6. Empty states tell the user the next action.
7. Permissions use native roles; no new role system.

## 6. Non-goals

Portfolio/program management, budgeting and invoicing, resource planning, risk and change registers, baselines, client portal, custom workflow/automation engine, AI features, integrations with other tools, mobile app, per-field custom report builder, multi-language beyond Frappe defaults.

## 7. Working rules

- One thread, one PR, in the order above. Short brief per thread.
- A feature not in section 4 is rejected unless Bishoy adds it here first.
- Each PR updates the checkbox list below.

- [x] 0 Plan  - [x] 1 Foundation  - [x] 2 Sprint+Epic  - [x] 3 Backlog  - [x] 4 Board  - [x] 5 Issue UX  - [x] 6 Search  - [x] 7 Reports  - [x] 8 Roadmap  - [x] 9 Cleanup  - [x] 10 Release/docs (v0.1.0 tagged)
