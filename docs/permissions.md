# Permission matrix

R = read, W = write, C = create, D = delete. Generated from the DocType definitions (`python dev/gen_docs.py`).
Row-level visibility is applied on top in `frappe_pm/permissions.py`: private projects and their tasks are visible only to members and to System Manager, PM Admin and Project Manager.
Notification preferences are personal: everyone except System Manager and PM Admin sees only their own record. Clients use the portal (`/pm-projects`) and never see Desk.

| DocType | System Manager | PM Admin | Project Manager | Team Member | PM Viewer | PM Client |
|---|---|---|---|---|---|---|
| Agile Epic | RWCD | - | - | - | - | - |
| Agile Sprint | RWCD | - | - | - | - | - |
| PM Activity Type | RWCD | RWCD | RWCD | RWC | R | - |
| PM Announcement | RWCD | RWCD | RWCD | RWC | R | - |
| PM Automation Rule | RWCD | RWCD | RWCD | RWC | R | - |
| PM Baseline | RWCD | RWCD | RWCD | RWC | R | - |
| PM Change Request | RWCD | RWCD | RWCD | RWC | R | - |
| PM Decision | RWCD | RWCD | RWCD | RWC | R | - |
| PM Epic | RWCD | RWCD | RWCD | RWC | R | - |
| PM Expense Claim | RWCD | RWCD | RWCD | RWC | R | - |
| PM Holiday List | RWCD | RWCD | RWCD | RWC | R | - |
| PM Invoice | RWCD | RWCD | RWCD | RWC | R | - |
| PM Issue | RWCD | RWCD | RWCD | RWC | R | - |
| PM Meeting Note | RWCD | RWCD | RWCD | RWC | R | - |
| PM Milestone | RWCD | RWCD | RWCD | RWC | R | - |
| PM Notification Preference | RWCD | RWCD | RWCD | RWC | R | - |
| PM Project | RWCD | RWCD | RWCD | RWC | R | - |
| PM Project Budget | RWCD | RWCD | RWCD | RWC | R | - |
| PM Project Favourite | RWCD | RWCD | RWCD | RWC | R | - |
| PM Project Template | RWCD | RWCD | RWCD | RWC | R | - |
| PM Project Type | RWCD | RWCD | RWCD | RWC | R | - |
| PM Rate Card | RWCD | RWCD | RWCD | - | - | - |
| PM Release | RWCD | RWCD | RWCD | RWC | R | - |
| PM Resource Allocation | RWCD | RWCD | RWCD | RWC | R | - |
| PM Resource Profile | RWCD | RWCD | RWCD | RWC | R | - |
| PM Retrospective | RWCD | RWCD | RWCD | RWC | R | - |
| PM Risk | RWCD | RWCD | RWCD | RWC | R | - |
| PM Saved View | RWCD | RWCD | RWCD | RWC | R | - |
| PM Settings | RWCD | RWCD | RWCD | RWC | R | - |
| PM Skill | RWCD | RWCD | RWCD | RWC | R | - |
| PM Sprint | RWCD | RWCD | RWCD | RWC | R | - |
| PM Stakeholder | RWCD | RWCD | RWCD | RWC | R | - |
| PM Status Update | RWCD | RWCD | RWCD | RWC | R | - |
| PM Task | RWCD | RWCD | RWCD | RWC | R | - |
| PM Team | RWCD | RWCD | RWCD | RWC | R | - |
| PM Timesheet | RWCD | RWCD | RWCD | RWC | R | - |

## Row-level scope

PM Project and every project-linked DocType (tasks, sprints, milestones, epics, releases, issues, risks, change requests, decisions, baselines, stakeholders, status updates, meeting notes, retrospectives, announcements, budgets, resource allocations) are filtered by project membership for everyone except System Manager, PM Admin and Project Manager. With **Restrict Users to Their Own Projects** (PM Settings, on by default) even public projects are hidden from non-members; turn it off to let everyone see public projects. Private projects are always members-only.

## Field-level permissions (permlevel 1)

Only System Manager, PM Admin and Project Manager can read or edit these fields:

| DocType | Fields |
|---|---|
| PM Project | Budget, Actual Cost, Contract Value |
| PM Resource Profile | Billing Rate, Costing Rate |
