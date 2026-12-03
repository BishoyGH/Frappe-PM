# Admin guide

## Install
```
bench get-app frappe_pm <path-or-url>
bench --site <site> install-app frappe_pm
```
Installing creates the roles (PM Admin, Project Manager, Team Member, PM Viewer, PM Client), default activity and project types, the Kanban board, the approval workflows and the project health dashboard. `bench migrate` applies later patches.

## Roles
See the [permission matrix](permissions.md). Give managers *Project Manager*, contributors *Team Member*, read-only staff *PM Viewer*, external customers *PM Client*, and settings owners *PM Admin*.

## PM Settings
Defaults (working days, statuses, notifications, feature toggles). Edit custom statuses, priorities and types in their masters.

## Default templates
Create reusable *PM Project Templates* with a task tree under **Projects > Project Template**. Export them as fixtures to ship them with a site: `bench --site <site> export-fixtures`. Create a project from a template with **Create from Template**.

Install and migrate create three starter templates: *Software Delivery*, *Client Onboarding* and *Marketing Campaign*. They are only created when missing, so you can edit or delete them. To bring back a deleted one, open **PM Settings** and choose **Setup > Install Default Templates**.

## Holiday list and working days
Create a *PM Holiday List* (search the awesomebar) and choose it as the *Holiday List* in **PM Settings**. Task dates created from a template skip those dates as well as non-working weekdays (*Working Days*).

## Time zones
A task is overdue when its due date is before today in the viewing user's time zone (set on the User), falling back to the system time zone. The Overdue Tasks and My Day reports use the same rule.

## Change request approval
Change requests follow the *PM Change Request Approval* workflow: Draft, Pending Approval, Approved or Rejected, then Implemented. Team Members submit and withdraw; Project Managers approve, reject, mark implemented or reopen. Approvers cannot approve their own requests.

## Assignment Rule preset
Install and migrate create a disabled Frappe Assignment Rule named `PM Task Round Robin`. To use it: open **Assignment Rule**, add your team under *Assignment Rule Users*, and clear *Disabled*. New PM Tasks without an assignee are then assigned round-robin.

## Demo data
`bench --site <site> execute frappe_pm.demo.generate` loads sample projects, tasks, sprints and time logs. Use it on test sites only.

## Scheduler and queues
Daily jobs mark overdue tasks, send due alerts and refresh project health. Make sure the scheduler is enabled (`bench --site <site> enable-scheduler`) and workers run the `long` queue. See [operations](operations.md).

## Backup and restore
Frappe PM stores everything in the site database and private/public files, so standard bench backups cover it.
```
bench --site <site> backup --with-files          # sql.gz, files and private files in sites/<site>/private/backups
bench --site <site> restore <file>.sql.gz --with-public-files <public>.tar --with-private-files <private>.tar
bench --site <site> migrate                      # after restoring onto a newer app version
```
Schedule automatic backups with the site's `backup` scheduler or a cron job, copy them off the server, and test a restore on a staging site before upgrades. Take a backup before every `bench update`.

## Upgrades
Read the [CHANGELOG](../CHANGELOG.md), back up, `bench update` (or `bench --site <site> migrate`), then run `bench build`.
