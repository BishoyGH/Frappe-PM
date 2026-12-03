# Backlog and sprint planning

Open **Frappe PM > Sprint Planning** (`/app/pm-sprint-planning`), pick a project and a sprint.

- **Backlog** (left): tasks of the project that are in no sprint, ordered by `backlog_rank`. Drag a card up or down to rank it; the order is saved.
- **Sprint** (right): the tasks planned into the selected Planned or Active sprint. Drag a card from the backlog to plan it (a `Backlog` task becomes `Open`), or back to the backlog to unplan it (an `Open` task becomes `Backlog`). A capacity bar compares committed story points to the sprint's *Capacity (points)* and turns red when over capacity.
- **Sprint Board** tab: the selected sprint's tasks in Open / In Progress / In Review / Blocked / Completed columns with point totals. Drag a card to another column to change its status.

Completed sprints and sprints of other projects cannot be planned into. Everything respects project-scoped permissions: users need write access to a task to move it.

## API

| Method | Purpose |
|---|---|
| `frappe_pm.planning.get_planning(project, sprint=None)` | Backlog, sprint tasks, open sprints, capacity and committed points |
| `frappe_pm.planning.move_task(task, sprint=None, position=None)` | Plan into a sprint, or back to the backlog; optional drop position |
| `frappe_pm.planning.reorder(project, sprint, tasks)` | Save a full ordering (list of task names) |
| `frappe_pm.planning.get_board(sprint)` | Scrum board columns with tasks and points |
