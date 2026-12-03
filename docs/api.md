# REST API

All methods are whitelisted and called at `/api/method/<dotted.path>` with a logged-in session or API key.

| Method | Purpose |
|---|---|
| `frappe_pm.api.my_tasks` | Tasks assigned to the current user |
| `frappe_pm.api.project_overview` | Summary of one project |
| `frappe_pm.api.bulk_update_tasks` | Update several tasks at once |
| `frappe_pm.api.log_time` | Quick time entry |
| `frappe_pm.api.start_sprint` / `complete_sprint` | Sprint lifecycle with carry-over |
| `frappe_pm.api.start_timer` / `stop_timer` / `running_timer` | Task timer |
| `frappe_pm.planning.get_planning` / `move_task` / `reorder` / `get_board` | Backlog and sprint planning, see [planning.md](planning.md) |
| `frappe_pm.portal.my_projects` / `get_project` / `submit_request` | Client portal |

Standard Frappe resource endpoints (`/api/resource/PM Task`) also work and respect the permissions in [permissions.md](permissions.md).
