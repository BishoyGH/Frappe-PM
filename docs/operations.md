# Performance and reliability

- **Indexes.** `PM Task` has composite indexes on `(project, status)`, `(status, due_date)` and `(sprint, status)`; `PM Time Log` on `(project, task)`. They are created on `bench migrate`.
- **Background jobs.** The daily scheduler marks overdue tasks inline (one SQL pass) and enqueues due alerts and project health refresh on the `long` queue, so a slow job never blocks the scheduler.
- **Error logging.** A failing job step is rolled back and written to Frappe's *Error Log* (titled `Frappe PM: ...`); remaining steps and projects still run. Health refresh commits per project.
- **Report limits.** Reports read at most 5000 rows. Change it with `bench --site <site> set-config pm_report_row_limit 10000`.
