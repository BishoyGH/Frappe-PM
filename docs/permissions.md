# Permission matrix

R = read, W = write, C = create, D = delete. Generated from the DocType definitions (`python dev/gen_docs.py`).
Row-level visibility is applied on top in `frappe_pm/permissions.py`: private projects and their tasks are visible only to members and to System Manager, PM Admin and Project Manager.
Clients use the portal (`/pm-projects`) and never see Desk.

| DocType | System Manager | PM Admin | Project Manager | Team Member | PM Viewer | PM Client |
|---|---|---|---|---|---|---|
| PM Activity Type | RWCD | RWCD | RWCD | RWC | R | - |
| PM Announcement | RWCD | RWCD | RWCD | RWC | R | - |
| PM Automation Rule | RWCD | RWCD | RWCD | RWC | R | - |
| PM Baseline | RWCD | RWCD | RWCD | RWC | R | - |
| PM Change Request | RWCD | RWCD | RWCD | RWC | R | - |
| PM Decision | RWCD | RWCD | RWCD | RWC | R | - |
| PM Epic | RWCD | RWCD | RWCD | RWC | R | - |
| PM Issue | RWCD | RWCD | RWCD | RWC | R | - |
| PM Meeting Note | RWCD | RWCD | RWCD | RWC | R | - |
| PM Milestone | RWCD | RWCD | RWCD | RWC | R | - |
| PM Notification Preference † | RWCD | RWCD | RWCD | RWC | R | - |
| PM Project | RWCD | RWCD | RWCD | RWC | R | - |
| PM Project Budget | RWCD | RWCD | RWCD | RWC | R | - |
| PM Project Template | RWCD | RWCD | RWCD | RWC | R | - |
| PM Project Type | RWCD | RWCD | RWCD | RWC | R | - |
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

† Notification preferences are personal: everyone except System Manager and PM Admin sees and edits only their own record.
