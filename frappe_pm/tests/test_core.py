import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate


def make_project(**kw):
    return frappe.get_doc(
        {"doctype": "PM Project", "project_name": kw.pop("project_name", "Test Project"), **kw}
    ).insert()


def make_task(project, **kw):
    return frappe.get_doc(
        {"doctype": "PM Task", "subject": kw.pop("subject", "Test Task"), "project": project, **kw}
    ).insert()


class TestProject(FrappeTestCase):
    def test_dates_validated(self):
        with self.assertRaises(frappe.ValidationError):
            make_project(start_date=nowdate(), end_date=add_days(nowdate(), -1))

    def test_rollup(self):
        p = make_project()
        t1 = make_task(p.name)
        make_task(p.name, subject="Two")
        t1.status = "Completed"
        t1.save()
        p.reload()
        self.assertEqual((p.total_tasks, p.completed_tasks), (2, 1))
        self.assertEqual(p.percent_complete, 50)

    def test_duplicate_member(self):
        with self.assertRaises(frappe.ValidationError):
            make_project(members=[{"user": "Administrator"}, {"user": "Administrator"}])


class TestTask(FrappeTestCase):
    def test_due_before_start(self):
        p = make_project()
        with self.assertRaises(frappe.ValidationError):
            make_task(p.name, start_date=nowdate(), due_date=add_days(nowdate(), -2))

    def test_overdue_flag(self):
        p = make_project()
        t = make_task(p.name, due_date=add_days(nowdate(), -3))
        self.assertEqual(t.is_overdue, 1)

    def test_dependency_cycle(self):
        p = make_project()
        a, b = make_task(p.name, subject="A"), make_task(p.name, subject="B")
        b.append("depends_on", {"depends_on_task": a.name})
        b.save()
        a.append("depends_on", {"depends_on_task": b.name})
        with self.assertRaises(frappe.ValidationError):
            a.save()

    def test_parent_same_project(self):
        p1, p2 = make_project(), make_project(project_name="Other")
        parent = make_task(p1.name, is_group=1)
        with self.assertRaises(frappe.ValidationError):
            make_task(p2.name, parent_pm_task=parent.name)

    def test_recurring_spawns_next(self):
        p = make_project()
        t = make_task(p.name, is_recurring=1, recurrence="Weekly", due_date=nowdate())
        t.status = "Completed"
        t.save()
        self.assertEqual(frappe.db.count("PM Task", {"project": p.name}), 2)


class TestTimesheet(FrappeTestCase):
    def _sheet(self, logs):
        p = make_project()
        return frappe.get_doc(
            {
                "doctype": "PM Timesheet",
                "user": "Administrator",
                "time_logs": [{"project": p.name, **log} for log in logs],
            }
        )

    def test_hours_calculated(self):
        ts = self._sheet(
            [{"from_time": "2026-01-05 09:00:00", "to_time": "2026-01-05 11:30:00", "billable": 1}]
        ).insert()
        self.assertEqual(ts.total_hours, 2.5)

    def test_overlap_rejected(self):
        with self.assertRaises(frappe.ValidationError):
            self._sheet(
                [
                    {"from_time": "2026-01-05 09:00:00", "to_time": "2026-01-05 11:00:00"},
                    {"from_time": "2026-01-05 10:00:00", "to_time": "2026-01-05 12:00:00"},
                ]
            ).insert()


class TestSprint(FrappeTestCase):
    def test_single_active_sprint(self):
        p = make_project()
        mk = lambda n, s: frappe.get_doc(
            {
                "doctype": "PM Sprint",
                "sprint_name": n,
                "project": p.name,
                "status": s,
                "start_date": nowdate(),
                "end_date": add_days(nowdate(), 14),
            }
        ).insert()
        mk("S1", "Active")
        with self.assertRaises(frappe.ValidationError):
            mk("S2", "Active")


class TestExtended(FrappeTestCase):
    def test_risk_score(self):
        p = make_project()
        r = frappe.get_doc(
            {
                "doctype": "PM Risk",
                "title": "R",
                "project": p.name,
                "probability": "High",
                "impact": "Critical",
            }
        ).insert()
        self.assertEqual(r.score, 12)

    def test_budget_totals(self):
        p = make_project()
        b = frappe.get_doc(
            {
                "doctype": "PM Project Budget",
                "project": p.name,
                "lines": [{"category": "Labor", "planned_amount": 100, "actual_amount": 30}],
            }
        ).insert()
        self.assertEqual(b.variance, 70)

    def test_reports_run(self):
        from frappe_pm.frappe_pm.report.pm_overdue_tasks.pm_overdue_tasks import execute

        cols, rows = execute({})
        self.assertTrue(cols)


class TestApi(FrappeTestCase):
    def test_bulk_update_rejects_unknown_field(self):
        from frappe_pm.api import bulk_update_tasks

        with self.assertRaises(frappe.ValidationError):
            bulk_update_tasks("[]", '{"owner": "x"}')

    def test_overview(self):
        from frappe_pm.api import project_overview

        p = make_project()
        make_task(p.name)
        self.assertEqual(project_overview(p.name)["project"], p.name)


class TestSprintActions(FrappeTestCase):
    def test_start_and_complete_with_carry_over(self):
        from frappe_pm.api import complete_sprint, start_sprint

        p = make_project(project_name="Sprint Project")

        def sprint(name):
            return frappe.get_doc(
                {
                    "doctype": "PM Sprint",
                    "sprint_name": name,
                    "project": p.name,
                    "start_date": nowdate(),
                    "end_date": add_days(nowdate(), 14),
                }
            ).insert()

        s1, s2 = sprint("S1"), sprint("S2")
        done = make_task(p.name, subject="Done", sprint=s1.name, status="Completed")
        open_ = make_task(p.name, subject="Open", sprint=s1.name)
        start_sprint(s1.name)
        res = complete_sprint(s1.name, s2.name)
        self.assertEqual(res["carried_over"], 1)
        self.assertEqual(frappe.db.get_value("PM Task", open_.name, "sprint"), s2.name)
        self.assertEqual(frappe.db.get_value("PM Task", done.name, "sprint"), s1.name)
        self.assertEqual(frappe.db.get_value("PM Sprint", s1.name, "status"), "Completed")

    def test_timer_logs_time(self):
        from frappe_pm.api import start_timer, stop_timer

        p = make_project(project_name="Timer Project")
        t = make_task(p.name)
        start_timer(t.name)
        self.assertTrue(stop_timer())


class TestPortal(FrappeTestCase):
    def test_client_sees_only_own_projects(self):
        from frappe_pm.portal import client_projects, project_detail, submit_request

        email = "pm_client_test@example.com"
        if not frappe.db.exists("User", email):
            frappe.get_doc(
                {"doctype": "User", "email": email, "first_name": "Client", "send_welcome_email": 0}
            ).insert(ignore_permissions=True)
        mine = make_project(project_name="Mine", members=[{"user": email}])
        other = make_project(project_name="Other")
        names = [p.name for p in client_projects(email)]
        self.assertIn(mine.name, names)
        self.assertNotIn(other.name, names)
        self.assertEqual(project_detail(mine.name, email)["name"], mine.name)
        for status in ("Draft", "Issued"):
            frappe.db.sql(
                "insert into `tabPM Invoice` (name, project, status, invoice_date, creation, modified, docstatus)"
                " values (%s, %s, %s, %s, now(), now(), 0)",
                (f"PMT-{status}-{mine.name}", mine.name, status, frappe.utils.today()),
            )
        seen = [i.status for i in project_detail(mine.name, email)["invoices"]]
        self.assertEqual(seen, ["Issued"])
        self.assertEqual(project_detail(mine.name, email)["time_summary"], [])
        with self.assertRaises(frappe.PermissionError):
            project_detail(other.name, email)
        ms = frappe.get_doc(
            {"doctype": "PM Milestone", "milestone_name": "Deliv", "project": mine.name}
        ).insert()
        oms = frappe.get_doc(
            {"doctype": "PM Milestone", "milestone_name": "Theirs", "project": other.name}
        ).insert()
        frappe.set_user(email)
        try:
            from frappe_pm.portal import add_comment, respond_to_deliverable

            add_comment("PM Milestone", ms.name, "Looks good <b>so far</b>")
            with self.assertRaises(frappe.PermissionError):
                add_comment("PM Milestone", oms.name, "hi")
            with self.assertRaises(frappe.ValidationError):
                respond_to_deliverable(ms.name, "Approved")  # not requested yet
            frappe.db.set_value("PM Milestone", ms.name, "client_approval", "Awaiting Client")
            with self.assertRaises(frappe.ValidationError):
                respond_to_deliverable(ms.name, "Changes Requested")  # feedback required
            respond_to_deliverable(ms.name, "Approved", "Nice")
            self.assertEqual(frappe.db.get_value("PM Milestone", ms.name, "client_approval"), "Approved")
            shown = project_detail(mine.name, email)["milestones"][0]["comments"]
            self.assertEqual(len(shown), 1)
            self.assertNotIn("<b>", shown[0].content)
            self.assertEqual(project_detail(mine.name, email)["files"], [])
            self.assertTrue(submit_request(mine.name, "Need change"))
            with self.assertRaises(frappe.PermissionError):
                submit_request(other.name, "Nope")
        finally:
            frappe.set_user("Administrator")


class TestSprintReports(FrappeTestCase):
    def test_velocity_and_sprint_report(self):
        from frappe_pm.frappe_pm.report.pm_sprint_report.pm_sprint_report import execute as sprint_report
        from frappe_pm.frappe_pm.report.pm_sprint_velocity.pm_sprint_velocity import execute as velocity

        p = make_project(project_name="Report Project")
        s = frappe.get_doc(
            {
                "doctype": "PM Sprint",
                "sprint_name": "R1",
                "project": p.name,
                "start_date": nowdate(),
                "end_date": add_days(nowdate(), 7),
            }
        ).insert()
        make_task(p.name, subject="A", sprint=s.name, status="Completed", story_points=3)
        make_task(p.name, subject="B", sprint=s.name, story_points=2)
        s.reload()
        s.status = "Completed"
        s.save()
        cols, rows, _msg, chart = velocity({"project": p.name})
        self.assertEqual(rows[0].completed_points, 3)
        self.assertEqual(rows[0].committed_points, 5)
        self.assertEqual(len(chart["data"]["datasets"]), 2)
        _cols, task_rows = sprint_report({"sprint": s.name})
        self.assertEqual(sorted(r.outcome for r in task_rows), ["Completed", "Incomplete"])


class TestDefaultBoard(FrappeTestCase):
    def test_default_kanban_board_exists(self):
        board = frappe.get_doc("Kanban Board", "PM Task Board")
        self.assertEqual(board.field_name, "status")
        self.assertIn("In Progress", [c.column_name for c in board.columns])


class TestBurndown(FrappeTestCase):
    def test_burndown_rows(self):
        from frappe_pm.frappe_pm.report.pm_sprint_burndown.pm_sprint_burndown import execute

        p = make_project(project_name="Burndown Project")
        s = frappe.get_doc(
            {
                "doctype": "PM Sprint",
                "sprint_name": "B1",
                "project": p.name,
                "start_date": nowdate(),
                "end_date": add_days(nowdate(), 4),
            }
        ).insert()
        make_task(p.name, subject="Done", sprint=s.name, status="Completed", story_points=3)
        make_task(p.name, subject="Todo", sprint=s.name, story_points=2)
        _cols, rows, _msg, chart = execute({"sprint": s.name})
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0]["ideal"], 5)
        self.assertEqual(rows[-1]["ideal"], 0)
        self.assertEqual(rows[0]["remaining"], 2)
        self.assertEqual(len(chart["data"]["datasets"]), 2)


class TestMyDay(FrappeTestCase):
    def test_buckets(self):
        from frappe.desk.form import assign_to

        from frappe_pm.frappe_pm.report.pm_my_day.pm_my_day import execute

        p = make_project(project_name="MyDay Project")
        for subject, due in (
            ("late", add_days(nowdate(), -2)),
            ("today", nowdate()),
            ("far", add_days(nowdate(), 30)),
        ):
            t = make_task(p.name, subject=subject, due_date=due)
            assign_to.add({"assign_to": ["Administrator"], "doctype": "PM Task", "name": t.name})
        _cols, rows, _msg, _chart = execute()
        mine = {r["subject"]: r["bucket"] for r in rows if r["project"] == p.name}
        self.assertEqual(mine, {"late": "Overdue", "today": "Due Today"})


class TestTimeReports(FrappeTestCase):
    def test_time_summary_and_variance(self):
        from frappe_pm.api import log_time
        from frappe_pm.frappe_pm.report.pm_hours_variance.pm_hours_variance import execute as variance
        from frappe_pm.frappe_pm.report.pm_time_summary.pm_time_summary import execute as summary
        from frappe_pm.utils import approve_timesheet

        frappe.db.set_single_value("PM Settings", "allow_overlapping_time", 1)
        p = make_project(project_name="Time Report Project")
        t = make_task(p.name, estimated_hours=4)
        approve_timesheet(log_time(p.name, 2, task=t.name, billable=1))
        log_time(p.name, 1, task=t.name, billable=0)
        _c, rows, _m, _ch = summary({"project": p.name})
        self.assertEqual((rows[0].hours, rows[0].billable_hours, rows[0].non_billable_hours), (3, 2, 1))
        _c, rows, _m, _ch = summary({"project": p.name, "group_by": "User"})
        self.assertEqual(rows[0].grp, frappe.session.user)
        _c, rows, _m, _ch = variance({"project": p.name})
        self.assertEqual((rows[0]["estimated_hours"], rows[0]["actual_hours"]), (4, 2))
        self.assertEqual(rows[0]["variance"], -2)


class TestTaskWorkflow(FrappeTestCase):
    EMAIL = "pm-workflow-member@example.com"

    def setUp(self):
        if not frappe.db.exists("User", self.EMAIL):
            u = frappe.get_doc(
                {"doctype": "User", "email": self.EMAIL, "first_name": "Wf", "send_welcome_email": 0}
            )
            u.append("roles", {"role": "Team Member"})
            u.insert(ignore_permissions=True)
        self.addCleanup(frappe.set_user, "Administrator")

    def move(self, name, status, user):
        frappe.set_user(user)
        doc = frappe.get_doc("PM Task", name)
        doc.status = status
        doc.save()

    def test_workflow_installed(self):
        wf = frappe.get_doc("Workflow", "PM Task Status")
        self.assertTrue(wf.is_active)
        self.assertEqual(wf.workflow_state_field, "status")
        self.assertEqual(
            {s.state for s in wf.states},
            {"Backlog", "Open", "In Progress", "In Review", "Blocked", "Completed", "Cancelled"},
        )

    def test_member_cannot_complete_but_manager_can(self):
        p = make_project(members=[{"user": self.EMAIL}])
        t = make_task(p.name)
        self.move(t.name, "In Progress", self.EMAIL)
        self.move(t.name, "In Review", self.EMAIL)
        with self.assertRaises(frappe.ValidationError):
            self.move(t.name, "Completed", self.EMAIL)
        self.move(t.name, "Completed", "Administrator")
        self.assertEqual(frappe.db.get_value("PM Task", t.name, "status"), "Completed")

    def test_invalid_transition_rejected(self):
        p = make_project()
        t = make_task(p.name)
        with self.assertRaises(frappe.ValidationError):
            self.move(t.name, "In Review", "Administrator")


class TestTimesheetWorkflow(FrappeTestCase):
    EMAIL = "pm-ts-member@example.com"

    def setUp(self):
        if not frappe.db.exists("User", self.EMAIL):
            u = frappe.get_doc(
                {"doctype": "User", "email": self.EMAIL, "first_name": "Ts", "send_welcome_email": 0}
            )
            u.append("roles", {"role": "Team Member"})
            u.insert(ignore_permissions=True)
        self.addCleanup(frappe.set_user, "Administrator")
        frappe.db.set_single_value("PM Settings", "allow_overlapping_time", 1)

    def sheet(self):
        from frappe_pm.api import log_time

        return log_time(make_project().name, 2, billable=1)

    def act(self, name, action, user):
        from frappe.model.workflow import apply_workflow

        frappe.set_user(user)
        return apply_workflow(frappe.get_doc("PM Timesheet", name), action)

    def test_workflow_installed(self):
        wf = frappe.get_doc("Workflow", "PM Timesheet Approval")
        self.assertTrue(wf.is_active)
        self.assertEqual(wf.workflow_state_field, "workflow_state")
        self.assertEqual(
            {s.state for s in wf.states}, {"Draft", "Pending Approval", "Approved", "Rejected", "Cancelled"}
        )

    def test_new_timesheet_starts_as_draft(self):
        self.assertEqual(frappe.db.get_value("PM Timesheet", self.sheet(), "workflow_state"), "Draft")

    def test_approval_submits_document(self):
        name = self.sheet()
        self.act(name, "Submit for Approval", "Administrator")
        self.assertEqual(frappe.db.get_value("PM Timesheet", name, "docstatus"), 0)
        self.act(name, "Approve", "Administrator")
        self.assertEqual(
            frappe.db.get_value("PM Timesheet", name, ["docstatus", "workflow_state", "status"]),
            (1, "Approved", "Submitted"),
        )

    def test_member_cannot_approve(self):
        name = self.sheet()
        self.act(name, "Submit for Approval", "Administrator")
        with self.assertRaises(frappe.ValidationError):
            self.act(name, "Approve", self.EMAIL)

    def test_reject_and_revise(self):
        name = self.sheet()
        self.act(name, "Submit for Approval", "Administrator")
        self.act(name, "Reject", "Administrator")
        self.assertEqual(frappe.db.get_value("PM Timesheet", name, "workflow_state"), "Rejected")
        self.act(name, "Revise", "Administrator")
        self.assertEqual(frappe.db.get_value("PM Timesheet", name, "workflow_state"), "Draft")


class TestTimesheetSelfApproval(FrappeTestCase):
    MANAGERS = ("pm-ts-mgr-a@example.com", "pm-ts-mgr-b@example.com")

    def setUp(self):
        for email in self.MANAGERS:
            if not frappe.db.exists("User", email):
                u = frappe.get_doc(
                    {"doctype": "User", "email": email, "first_name": "Mgr", "send_welcome_email": 0}
                )
                u.append("roles", {"role": "Project Manager"})
                u.append("roles", {"role": "Team Member"})
                u.insert(ignore_permissions=True)
        self.addCleanup(frappe.set_user, "Administrator")
        frappe.db.set_single_value("PM Settings", "allow_overlapping_time", 1)

    def pending_sheet(self, owner):
        from frappe.model.workflow import apply_workflow

        from frappe_pm.api import log_time

        frappe.set_user(owner)
        name = log_time(make_project().name, 2, billable=1)
        apply_workflow(frappe.get_doc("PM Timesheet", name), "Submit for Approval")
        return name

    def act(self, name, action, user):
        from frappe.model.workflow import apply_workflow

        frappe.set_user(user)
        return apply_workflow(frappe.get_doc("PM Timesheet", name), action)

    def test_approver_cannot_approve_own_timesheet(self):
        name = self.pending_sheet(self.MANAGERS[0])
        with self.assertRaises(frappe.ValidationError):
            self.act(name, "Approve", self.MANAGERS[0])

    def test_approver_cannot_reject_own_timesheet(self):
        name = self.pending_sheet(self.MANAGERS[0])
        with self.assertRaises(frappe.ValidationError):
            self.act(name, "Reject", self.MANAGERS[0])

    def test_another_manager_can_approve(self):
        name = self.pending_sheet(self.MANAGERS[0])
        self.act(name, "Approve", self.MANAGERS[1])
        self.assertEqual(frappe.db.get_value("PM Timesheet", name, "workflow_state"), "Approved")

    def test_patch_is_idempotent(self):
        from frappe_pm.install import block_timesheet_self_approval

        block_timesheet_self_approval()
        rows = frappe.get_all(
            "Workflow Transition",
            filters={"parent": "PM Timesheet Approval", "action": ["in", ["Approve", "Reject"]]},
            pluck="allow_self_approval",
        )
        self.assertEqual(rows, [0, 0])

    def test_notifications_installed(self):
        for name in ("PM Timesheet Pending Approval", "PM Timesheet Decision"):
            self.assertTrue(frappe.db.get_value("Notification", name, "enabled"))

    def test_pending_approval_notifies_managers(self):
        name = self.pending_sheet(self.MANAGERS[0])
        frappe.set_user("Administrator")
        self.assertTrue(
            frappe.db.exists(
                "Notification Log",
                {"document_type": "PM Timesheet", "document_name": name, "for_user": self.MANAGERS[1]},
            )
        )


class TestDueAlerts(FrappeTestCase):
    def setUp(self):
        from frappe.desk.form import assign_to

        frappe.db.delete("Notification Log", {"document_type": "PM Task"})
        frappe.db.set_single_value("PM Settings", {"overdue_alerts": 1, "due_soon_days": 2})
        self.project = make_project().name
        self.assign = lambda t: assign_to.add(
            {"assign_to": ["Administrator"], "doctype": "PM Task", "name": t.name}
        )

    def logs(self, task):
        return frappe.get_all(
            "Notification Log",
            filters={"document_name": task.name, "for_user": "Administrator"},
            pluck="subject",
        )

    def test_overdue_and_due_soon(self):
        from frappe_pm.tasks import send_due_alerts

        late = make_task(self.project, subject="Late", due_date=add_days(nowdate(), -3))
        soon = make_task(self.project, subject="Soon", due_date=add_days(nowdate(), 2))
        far = make_task(self.project, subject="Far", due_date=add_days(nowdate(), 9))
        done = make_task(self.project, subject="Done", due_date=add_days(nowdate(), -3), status="Completed")
        for t in (late, soon, far, done):
            self.assign(t)
        send_due_alerts()
        self.assertTrue(self.logs(late)[0].startswith("Overdue"))
        self.assertTrue(self.logs(soon)[0].startswith("Due soon"))
        self.assertEqual(self.logs(far), [])
        self.assertEqual(self.logs(done), [])

    def test_no_duplicates_same_day(self):
        from frappe_pm.tasks import send_due_alerts

        t = make_task(self.project, due_date=nowdate())
        self.assign(t)
        send_due_alerts()
        send_due_alerts()
        self.assertEqual(len(self.logs(t)), 1)
        self.assertTrue(self.logs(t)[0].startswith("Due today"))

    def test_disabled_setting(self):
        from frappe_pm.tasks import send_due_alerts

        frappe.db.set_single_value("PM Settings", "overdue_alerts", 0)
        frappe.clear_cache(doctype="PM Settings")
        t = make_task(self.project, due_date=add_days(nowdate(), -1))
        self.assign(t)
        self.assertEqual(send_due_alerts(), 0)
        self.assertEqual(self.logs(t), [])


class TestWatchers(FrappeTestCase):
    WATCHER = "pm-watcher@example.com"

    def setUp(self):
        from frappe_pm import notifications as n

        self.n = n
        if not frappe.db.exists("User", self.WATCHER):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": self.WATCHER,
                    "first_name": "Watcher",
                    "send_welcome_email": 0,
                    "roles": [{"role": "Project Manager"}, {"role": "Team Member"}],
                }
            ).insert(ignore_permissions=True)
        frappe.db.delete("Notification Log", {"for_user": self.WATCHER})
        frappe.db.delete("PM Notification Preference", {"user": self.WATCHER})
        frappe.db.delete("Document Follow", {"user": self.WATCHER})
        self.task = make_task(make_project().name)

    def watch(self, doctype="PM Task", name=None):
        frappe.set_user(self.WATCHER)
        self.addCleanup(frappe.set_user, "Administrator")
        self.n.watch(doctype, name or self.task.name)
        frappe.set_user("Administrator")

    def logs(self):
        return frappe.get_all(
            "Notification Log",
            filters={"for_user": self.WATCHER, "document_name": self.task.name},
            pluck="subject",
        )

    def test_watch_and_unwatch(self):
        self.watch()
        self.assertTrue(self.n.is_watching("PM Task", self.task.name, self.WATCHER))
        self.watch()  # idempotent
        self.assertEqual(self.n.watchers("PM Task", self.task.name), [self.WATCHER])
        frappe.set_user(self.WATCHER)
        self.n.unwatch("PM Task", self.task.name)
        frappe.set_user("Administrator")
        self.assertFalse(self.n.is_watching("PM Task", self.task.name, self.WATCHER))

    def test_only_tasks_and_projects(self):
        with self.assertRaises(frappe.ValidationError):
            self.n.watch("PM Sprint", "x")

    def test_status_change_notifies_watcher(self):
        self.watch()
        self.task.status = "In Progress"
        self.task.save()
        self.assertEqual(len(self.logs()), 1)
        self.assertIn("In Progress", self.logs()[0])

    def test_actor_not_notified_about_own_change(self):
        self.watch()
        frappe.set_user(self.WATCHER)
        task = frappe.get_doc("PM Task", self.task.name)
        task.status = "In Progress"
        task.save()
        frappe.set_user("Administrator")
        self.assertEqual(self.logs(), [])

    def test_comment_notifies_watcher(self):
        self.watch()
        self.task.add_comment("Comment", "Looks good")
        self.assertEqual(len(self.logs()), 1)
        self.assertIn("comment", self.logs()[0].lower())

    def test_project_watch_covers_tasks(self):
        self.watch("PM Project", self.task.project)
        self.task.add_comment("Comment", "hello")
        self.assertEqual(len(self.logs()), 1)

    def test_unwatched_gets_nothing(self):
        self.task.add_comment("Comment", "hello")
        self.assertEqual(self.logs(), [])

    def test_opt_out_of_watched_changes(self):
        self.watch()
        frappe.get_doc(
            {"doctype": "PM Notification Preference", "user": self.WATCHER, "notify_watched_changes": 0}
        ).insert()
        self.task.add_comment("Comment", "hello")
        self.assertEqual(self.logs(), [])

    def test_opt_out_of_due_alerts(self):
        from frappe.desk.form import assign_to

        from frappe_pm.tasks import send_due_alerts

        frappe.db.set_single_value("PM Settings", {"overdue_alerts": 1, "due_soon_days": 2})
        task = make_task(self.task.project, subject="Late", due_date=add_days(nowdate(), -1))
        assign_to.add({"assign_to": [self.WATCHER], "doctype": "PM Task", "name": task.name})
        frappe.get_doc(
            {"doctype": "PM Notification Preference", "user": self.WATCHER, "notify_due_alerts": 0}
        ).insert()
        send_due_alerts()
        # Frappe's own "assigned to you" log is expected; no overdue alert may be created
        subjects = frappe.get_all(
            "Notification Log",
            filters={"for_user": self.WATCHER, "document_name": task.name},
            pluck="subject",
        )
        self.assertFalse([s for s in subjects if s.startswith("Overdue")])

    def test_preferences_default_on_and_created_once(self):
        frappe.set_user(self.WATCHER)
        self.assertEqual(self.n.my_preferences(), self.WATCHER)
        self.assertEqual(self.n.my_preferences(), self.WATCHER)
        frappe.set_user("Administrator")
        self.assertTrue(self.n.wants(self.WATCHER, self.n.WATCHED))
        self.assertTrue(self.n.wants(self.WATCHER, self.n.ALERTS))


class TestEmailAndPreferenceAccess(TestWatchers):
    OTHER = "pm-other@example.com"

    def setUp(self):
        super().setUp()
        from frappe_pm.demo import ensure_outbound_email

        ensure_outbound_email()
        if not frappe.db.exists("User", self.OTHER):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": self.OTHER,
                    "first_name": "Other",
                    "send_welcome_email": 0,
                    "roles": [{"role": "Team Member"}],
                }
            ).insert(ignore_permissions=True)
        frappe.db.delete("PM Notification Preference", {"user": self.OTHER})
        frappe.db.delete("Email Queue Recipient", {"recipient": self.WATCHER})

    def emails(self):
        return frappe.get_all("Email Queue Recipient", filters={"recipient": self.WATCHER}, pluck="parent")

    def test_status_change_is_emailed(self):
        self.watch()
        self.task.status = "In Progress"
        self.task.save()
        self.assertEqual(len(self.emails()), 1)

    def test_email_opt_out_keeps_in_app_notification(self):
        frappe.get_doc(
            {"doctype": "PM Notification Preference", "user": self.WATCHER, "email_notifications": 0}
        ).insert()
        self.watch()
        self.task.add_comment("Comment", "hello")
        self.assertEqual(len(self.logs()), 1)
        self.assertEqual(self.emails(), [])

    def test_email_opt_back_in(self):
        pref = frappe.get_doc(
            {"doctype": "PM Notification Preference", "user": self.WATCHER, "email_notifications": 0}
        ).insert()
        pref.email_notifications = 1
        pref.save()
        self.watch()
        self.task.add_comment("Comment", "hello")
        self.assertEqual(len(self.emails()), 1)

    def test_preferences_are_private(self):
        for user in (self.WATCHER, self.OTHER):
            frappe.get_doc({"doctype": "PM Notification Preference", "user": user}).insert()
        frappe.set_user(self.WATCHER)
        self.addCleanup(frappe.set_user, "Administrator")
        self.assertEqual(frappe.get_list("PM Notification Preference", pluck="name"), [self.WATCHER])
        self.assertFalse(frappe.has_permission("PM Notification Preference", "read", self.OTHER))
        self.assertTrue(frappe.has_permission("PM Notification Preference", "write", self.WATCHER))
        frappe.set_user("Administrator")
        self.assertGreaterEqual(len(frappe.get_list("PM Notification Preference", pluck="name")), 2)


class TestAssignmentAndMentions(FrappeTestCase):
    USER = "pm-assignee@example.com"

    def setUp(self):
        from frappe_pm import notifications as n

        self.n = n
        from frappe_pm.demo import ensure_outbound_email

        ensure_outbound_email()
        if not frappe.db.exists("User", self.USER):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": self.USER,
                    "first_name": "Assignee",
                    "send_welcome_email": 0,
                    "roles": [{"role": "Team Member"}],
                }
            ).insert(ignore_permissions=True)
        frappe.db.delete("Notification Log", {"for_user": self.USER})
        frappe.db.delete("PM Notification Preference", {"user": self.USER})
        frappe.db.delete("Email Queue Recipient", {"recipient": self.USER})
        self.task = make_task(make_project().name)

    def subjects(self):
        return frappe.get_all("Notification Log", filters={"for_user": self.USER}, pluck="subject")

    def emails(self):
        return frappe.get_all("Email Queue Recipient", filters={"recipient": self.USER}, pluck="parent")

    def assign(self):
        from frappe.desk.form import assign_to

        assign_to.add({"assign_to": [self.USER], "doctype": "PM Task", "name": self.task.name})

    def unassign(self):
        from frappe.desk.form import assign_to

        assign_to.remove("PM Task", self.task.name, self.USER)

    def test_assignment_notifies_and_emails(self):
        self.assign()
        self.assertEqual(len(self.subjects()), 1)
        self.assertEqual(len(self.emails()), 1)

    def test_reassignment_notifies_old_assignee(self):
        self.assign()
        self.unassign()
        self.assertIn("You were unassigned from Test Task", self.subjects())

    def test_self_assignment_is_silent(self):
        frappe.set_user(self.USER)
        self.addCleanup(frappe.set_user, "Administrator")
        frappe.get_doc(
            {
                "doctype": "ToDo",
                "allocated_to": self.USER,
                "reference_type": "PM Task",
                "reference_name": self.task.name,
                "description": "x",
            }
        ).insert(ignore_permissions=True)
        frappe.set_user("Administrator")
        self.assertEqual(self.subjects(), [])

    def test_opt_out_of_assignments(self):
        frappe.get_doc(
            {"doctype": "PM Notification Preference", "user": self.USER, "notify_assignments": 0}
        ).insert()
        self.assign()
        self.assertEqual(self.subjects(), [])

    def test_assignment_email_opt_out(self):
        frappe.get_doc(
            {"doctype": "PM Notification Preference", "user": self.USER, "email_notifications": 0}
        ).insert()
        self.assign()
        self.assertEqual(len(self.subjects()), 1)
        self.assertEqual(self.emails(), [])

    def mention(self):
        frappe.get_doc(
            {
                "doctype": "Notification Log",
                "type": "Mention",
                "for_user": self.USER,
                "subject": "Someone mentioned you",
                "document_type": "PM Task",
                "document_name": self.task.name,
            }
        ).insert(ignore_permissions=True)

    def test_mention_emailed_once(self):
        self.mention()
        self.assertEqual(len(self.emails()), 1)

    def test_mention_email_opt_out(self):
        frappe.get_doc(
            {"doctype": "PM Notification Preference", "user": self.USER, "email_notifications": 0}
        ).insert()
        self.mention()
        self.assertEqual(len(self.subjects()), 1)
        self.assertEqual(self.emails(), [])


class TestStatusDistribution(FrappeTestCase):
    def test_counts_per_project_and_status(self):
        from frappe_pm.frappe_pm.report.pm_task_status_distribution.pm_task_status_distribution import execute

        p = make_project(project_name="Distribution Project")
        make_task(p.name)
        make_task(p.name, subject="Two", status="Blocked")
        make_task(p.name, subject="Three", status="Blocked")
        cols, rows, _msg, chart = execute({"project": p.name})
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["Open"], rows[0]["Blocked"], rows[0]["total"]), (1, 2, 3))
        self.assertEqual(len(chart["data"]["datasets"]), 7)
        self.assertEqual(cols[-1]["fieldname"], "total")

    def test_dashboard_and_cards_exist(self):
        dash = frappe.get_doc("Dashboard", "PM Project Health")
        for row in dash.cards:
            self.assertTrue(frappe.db.exists("Number Card", row.card), row.card)
        for row in dash.charts:
            self.assertTrue(frappe.db.exists("Dashboard Chart", row.chart), row.chart)


class TestBudgetAndUtilization(FrappeTestCase):
    def test_budget_variance_health(self):
        from frappe_pm.frappe_pm.report.pm_budget_variance.pm_budget_variance import execute

        p = make_project(project_name="Budget Report Project")
        frappe.get_doc(
            {
                "doctype": "PM Project Budget",
                "project": p.name,
                "lines": [
                    {"category": "Labor", "planned_amount": 1000, "actual_amount": 950},
                    {"category": "Travel", "planned_amount": 500, "actual_amount": 200},
                ],
            }
        ).insert()
        _c, rows, _m, chart = execute({"project": p.name})
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["planned"], rows[0]["actual"], rows[0]["variance"]), (1500, 1150, 350))
        self.assertEqual(rows[0]["used_pct"], 76.7)
        self.assertEqual(rows[0]["health"], "On track")
        self.assertEqual(len(chart["data"]["datasets"]), 2)

    def test_timesheet_utilization(self):
        from frappe_pm.api import log_time
        from frappe_pm.frappe_pm.report.pm_timesheet_utilization.pm_timesheet_utilization import execute

        frappe.db.set_single_value("PM Settings", "allow_overlapping_time", 1)
        if not frappe.db.exists("PM Resource Profile", {"user": "Administrator"}):
            frappe.get_doc(
                {"doctype": "PM Resource Profile", "user": "Administrator", "weekly_capacity_hours": 40}
            ).insert()
        frappe.db.set_value("PM Resource Profile", {"user": "Administrator"}, "weekly_capacity_hours", 40)
        p = make_project(project_name="Utilization Project")
        log_time(p.name, 4, billable=1)
        log_time(p.name, 2, billable=0)
        _c, rows, _m, _ch = execute({"from_date": add_days(nowdate(), -1), "to_date": add_days(nowdate(), 5)})
        row = next(r for r in rows if r["user"] == "Administrator")
        self.assertEqual(row["capacity"], 40)
        self.assertGreaterEqual(row["hours"], 6)
        self.assertGreaterEqual(row["billable_hours"], 4)
        self.assertIsNotNone(row["utilization"])


class TestBudgetAlertsAndApproval(FrappeTestCase):
    def _budget(self, actual, status="Draft", threshold=90):
        p = make_project(project_name=f"Alert Project {actual} {status}")
        return frappe.get_doc(
            {
                "doctype": "PM Project Budget",
                "project": p.name,
                "status": status,
                "alert_threshold_percent": threshold,
                "lines": [{"category": "Labor", "planned_amount": 1000, "actual_amount": actual}],
            }
        ).insert()

    def _alerts(self, budget):
        return frappe.get_all(
            "Notification Log",
            filters={"document_type": "PM Project Budget", "document_name": budget.name},
            pluck="subject",
        )

    def test_alert_levels_fire_once(self):
        b = self._budget(500)
        self.assertEqual(self._alerts(b), [])
        b.lines[0].actual_amount = 920
        b.save()
        self.assertEqual(len(self._alerts(b)), 1)
        b.save()
        self.assertEqual(len(self._alerts(b)), 1, "same level must not alert twice")
        b.lines[0].actual_amount = 1100
        b.save()
        alerts = self._alerts(b)
        self.assertEqual(len(alerts), 2)
        self.assertTrue(any("exceeded" in a for a in alerts))

    def test_budget_workflow_exists_and_blocks_self_approval(self):
        wf = frappe.get_doc("Workflow", "PM Budget Approval")
        self.assertEqual(wf.document_type, "PM Project Budget")
        approve = [t for t in wf.transitions if t.action == "Approve"][0]
        self.assertEqual(approve.next_state, "Approved")
        self.assertEqual(approve.allow_self_approval, 0)


class TestReliability(FrappeTestCase):
    def test_report_limit_default_and_override(self):
        from frappe_pm.utils import DEFAULT_REPORT_LIMIT, report_limit

        self.assertEqual(report_limit(), DEFAULT_REPORT_LIMIT)
        for value, expected in ((50, 50), ("20", 20), (0, DEFAULT_REPORT_LIMIT), ("x", DEFAULT_REPORT_LIMIT)):
            frappe.conf.pm_report_row_limit = value
            try:
                self.assertEqual(report_limit(), expected)
            finally:
                del frappe.conf["pm_report_row_limit"]

    def test_report_respects_limit(self):
        from frappe_pm.frappe_pm.report.pm_overdue_tasks.pm_overdue_tasks import execute

        p = make_project()
        for _i in range(3):
            make_task(p.name, due_date=add_days(nowdate(), -2))
        frappe.conf.pm_report_row_limit = 2
        try:
            _cols, rows = execute({"project": p.name})
        finally:
            del frappe.conf["pm_report_row_limit"]
        self.assertEqual(len(rows), 2)

    def test_composite_indexes_exist(self):
        indexes = {r[2] for r in frappe.db.sql("show index from `tabPM Task`")}
        self.assertTrue(any(i.startswith("project_status") for i in indexes), indexes)
        self.assertTrue(any(i.startswith("status_due_date") for i in indexes), indexes)

    def test_daily_enqueues_heavy_jobs(self):
        from unittest.mock import patch

        from frappe_pm import tasks

        with patch.object(tasks.frappe, "enqueue") as enqueue:
            tasks.daily()
        queued = [c.args[0] for c in enqueue.call_args_list]
        self.assertIn("frappe_pm.tasks.send_due_alerts_job", queued)
        self.assertIn("frappe_pm.tasks.refresh_project_health_job", queued)

    def test_failed_step_is_logged_not_raised(self):
        from frappe_pm.tasks import run_safely

        def boom():
            raise RuntimeError("nope")

        before = frappe.db.count("Error Log")
        self.assertIsNone(run_safely(boom))
        self.assertEqual(frappe.db.count("Error Log"), before + 1)


class TestAssignmentRulePreset(FrappeTestCase):
    def test_preset_is_created_disabled_and_idempotent(self):
        from frappe_pm.install import ASSIGNMENT_RULE, create_assignment_rule_preset

        create_assignment_rule_preset()
        create_assignment_rule_preset()
        rule = frappe.get_doc("Assignment Rule", ASSIGNMENT_RULE)
        self.assertEqual(rule.document_type, "PM Task")
        self.assertEqual(rule.rule, "Round Robin")
        self.assertTrue(rule.disabled)


class TestVisibleMvp(FrappeTestCase):
    def test_archive_and_restore(self):
        p = make_project(project_name="Archive Me")
        p.archive()
        self.assertEqual(frappe.db.get_value("PM Project", p.name, "is_archived"), 1)
        p.restore()
        self.assertEqual(frappe.db.get_value("PM Project", p.name, "is_archived"), 0)
        comments = frappe.get_all(
            "Comment", filters={"reference_doctype": "PM Project", "reference_name": p.name}, pluck="content"
        )
        self.assertIn("Project archived", comments)
        self.assertIn("Project restored", comments)

    def test_archive_requires_write_permission(self):
        p = make_project(project_name="Locked")
        email = "pm_archive_viewer@example.com"
        if not frappe.db.exists("User", email):
            u = frappe.get_doc(
                {"doctype": "User", "email": email, "first_name": "Viewer", "send_welcome_email": 0}
            )
            u.append("roles", {"role": "PM Viewer"})
            u.insert(ignore_permissions=True)
        frappe.set_user(email)
        try:
            with self.assertRaises(frappe.PermissionError):
                frappe.get_doc("PM Project", p.name).archive()
        finally:
            frappe.set_user("Administrator")

    def test_project_activity_feed(self):
        from frappe_pm.api import project_activity

        p = make_project(project_name="Feed")
        t = make_task(p.name, subject="Feed task")
        t.status = "In Progress"
        t.save()
        t.add_comment("Comment", "Looks good")
        feed = project_activity(p.name)
        texts = [e["text"] for e in feed]
        self.assertIn("created task", texts)
        self.assertIn("commented on", texts)
        # Version rows are not written during unit tests, so check the formatter directly
        from frappe_pm.api import _version_text

        v = frappe._dict(data='{"changed": [["status", "Open", "In Progress"]]}')
        self.assertEqual(_version_text(v), "changed status from Open to In Progress on")
        self.assertEqual(feed, sorted(feed, key=lambda e: e["when"], reverse=True))
        self.assertTrue(all(e["user"] for e in feed))

    def test_my_work_number_cards(self):
        from frappe_pm.api import my_hours_this_week, my_open_tasks_count, my_overdue_tasks_count

        for fn in (my_open_tasks_count, my_overdue_tasks_count, my_hours_this_week):
            self.assertIn("value", fn())

    def test_role_workspaces(self):
        mine = frappe.get_doc("Workspace", "PM My Work")
        portfolio = frappe.get_doc("Workspace", "PM Portfolio")
        self.assertIn("Team Member", [r.role for r in mine.roles])
        self.assertNotIn("Team Member", [r.role for r in portfolio.roles])
        self.assertIn("Project Manager", [r.role for r in portfolio.roles])
        self.assertNotIn("Team Member", [r.role for r in frappe.get_doc("Workspace", "Frappe PM").roles])


class TestChangeRequestWorkflow(FrappeTestCase):
    EMAIL = "pm-cr-member@example.com"

    def setUp(self):
        if not frappe.db.exists("User", self.EMAIL):
            u = frappe.get_doc(
                {"doctype": "User", "email": self.EMAIL, "first_name": "Cr", "send_welcome_email": 0}
            )
            u.append("roles", {"role": "Team Member"})
            u.insert(ignore_permissions=True)
        self.addCleanup(frappe.set_user, "Administrator")

    def cr(self):
        return frappe.get_doc(
            {
                "doctype": "PM Change Request",
                "title": "Extra scope",
                "project": make_project(members=[{"user": self.EMAIL}]).name,
            }
        ).insert()

    def act(self, name, action, user):
        from frappe.model.workflow import apply_workflow

        frappe.set_user(user)
        return apply_workflow(frappe.get_doc("PM Change Request", name), action)

    def test_workflow_installed(self):
        wf = frappe.get_doc("Workflow", "PM Change Request Approval")
        self.assertTrue(wf.is_active)
        self.assertEqual(wf.workflow_state_field, "status")
        self.assertEqual(
            {s.state for s in wf.states}, {"Draft", "Pending Approval", "Approved", "Rejected", "Implemented"}
        )

    def test_approve_and_implement(self):
        cr = self.cr()
        self.assertEqual(cr.status, "Draft")
        self.act(cr.name, "Submit for Approval", "Administrator")
        self.act(cr.name, "Approve", "Administrator")
        self.act(cr.name, "Mark Implemented", "Administrator")
        self.assertEqual(frappe.db.get_value("PM Change Request", cr.name, "status"), "Implemented")

    def test_member_cannot_approve(self):
        cr = self.cr()
        self.act(cr.name, "Submit for Approval", "Administrator")
        with self.assertRaises(frappe.ValidationError):
            self.act(cr.name, "Approve", self.EMAIL)

    def test_reject_and_revise(self):
        cr = self.cr()
        self.act(cr.name, "Submit for Approval", "Administrator")
        self.act(cr.name, "Reject", "Administrator")
        self.act(cr.name, "Revise", "Administrator")
        self.assertEqual(frappe.db.get_value("PM Change Request", cr.name, "status"), "Draft")


class TestHolidaysAndTimezones(FrappeTestCase):
    def setUp(self):
        from datetime import date

        self.monday = date(2030, 1, 7)  # a Monday far from any real data
        hl = frappe.get_doc(
            {
                "doctype": "PM Holiday List",
                "list_name": "PM Test Holidays",
                "holidays": [{"holiday_date": "2030-01-08", "description": "Test day off"}],
            }
        ).insert()
        self.addCleanup(frappe.delete_doc, "PM Holiday List", hl.name, force=True)
        self.addCleanup(frappe.db.set_single_value, "PM Settings", "holiday_list", None)
        frappe.db.set_single_value("PM Settings", "working_days", "Mon Tue Wed Thu Fri")

    def test_holiday_ignored_without_list(self):
        from frappe_pm.utils import add_working_days

        self.assertEqual(str(add_working_days(self.monday, 1)), "2030-01-08")

    def test_holiday_skipped(self):
        from frappe_pm.utils import add_working_days, is_working_day, working_days_between

        frappe.db.set_single_value("PM Settings", "holiday_list", "PM Test Holidays")
        self.assertFalse(is_working_day("2030-01-08"))
        self.assertEqual(str(add_working_days(self.monday, 1)), "2030-01-09")
        self.assertEqual(str(add_working_days("2030-01-09", -1)), "2030-01-07")
        self.assertEqual(working_days_between("2030-01-07", "2030-01-10"), 2)

    def test_template_dates_skip_holiday(self):
        from frappe_pm.frappe_pm.doctype.pm_project.pm_project import create_from_template

        frappe.db.set_single_value("PM Settings", "holiday_list", "PM Test Holidays")
        tpl = frappe.get_doc(
            {
                "doctype": "PM Project Template",
                "template_name": "Holiday Template",
                "tasks": [{"subject": "Next day", "offset_days": 1, "duration_days": 1}],
            }
        ).insert()
        self.addCleanup(frappe.delete_doc, "PM Project Template", tpl.name, force=True)
        project = create_from_template(tpl.name, "Holiday Project", "2030-01-07")
        due = frappe.db.get_value("PM Task", {"project": project}, "due_date")
        self.assertEqual(str(due), "2030-01-09")

    def test_today_follows_user_timezone(self):
        from datetime import datetime, timezone

        from frappe_pm.utils import today

        now = datetime(2030, 1, 7, 23, 30, tzinfo=timezone.utc)
        frappe.db.set_value("User", "Administrator", "time_zone", "Pacific/Auckland")
        self.addCleanup(frappe.db.set_value, "User", "Administrator", "time_zone", None)
        self.assertEqual(str(today(now=now)), "2030-01-08")
        frappe.db.set_value("User", "Administrator", "time_zone", "America/Los_Angeles")
        self.assertEqual(str(today(now=now)), "2030-01-07")

    def test_overdue_uses_user_today(self):
        from frappe_pm.utils import today

        t = make_task(make_project().name, due_date=add_days(today(), -1))
        self.assertEqual(t.is_overdue, 1)
        t = make_task(make_project().name, due_date=today())
        self.assertEqual(t.is_overdue, 0)


class TestDefaultTemplates(FrappeTestCase):
    def test_defaults_installed_and_idempotent(self):
        from frappe_pm.api import install_default_templates

        for name in ("Software Delivery", "Client Onboarding", "Marketing Campaign"):
            self.assertTrue(frappe.db.exists("PM Project Template", name))
        self.assertEqual(install_default_templates()["created"], [])

    def test_wizard_recreates_deleted_template(self):
        from frappe_pm.api import install_default_templates

        frappe.delete_doc("PM Project Template", "Marketing Campaign", force=True)
        self.assertEqual(install_default_templates()["created"], ["Marketing Campaign"])
        self.assertEqual(len(frappe.get_doc("PM Project Template", "Marketing Campaign").tasks), 5)


class TestTaskDepth(FrappeTestCase):
    def test_reopen_needs_reason(self):
        p = make_project()
        t = make_task(p.name)
        t.status = "Completed"
        t.save()
        t.reload()
        t.status = "In Progress"
        with self.assertRaises(frappe.ValidationError):
            t.save()
        t.reload()
        t.status = "In Progress"
        t.reopen_reason = "Missed a case"
        t.save()
        self.assertEqual(t.status, "In Progress")

    def test_auto_close_parent(self):
        p = make_project()
        parent = make_task(p.name, subject="Parent", is_group=1)
        a = make_task(p.name, subject="A", parent_pm_task=parent.name)
        b = make_task(p.name, subject="B", parent_pm_task=parent.name)
        for t in (a, b):
            t.reload()
            t.status = "Completed"
            t.save()
        self.assertEqual(frappe.db.get_value("PM Task", parent.name, "status"), "Completed")

    def test_move_to_project(self):
        from frappe_pm.frappe_pm.doctype.pm_task.pm_task import move_to_project

        p1, p2 = make_project(project_name="From"), make_project(project_name="To")
        parent = make_task(p1.name, subject="Parent", is_group=1)
        child = make_task(p1.name, subject="Child", parent_pm_task=parent.name)
        res = move_to_project(parent.name, p2.name)
        self.assertEqual(res["moved"], 2)
        self.assertEqual(frappe.db.get_value("PM Task", child.name, "project"), p2.name)

    def test_blocking_info_and_links(self):
        from frappe_pm.frappe_pm.doctype.pm_task.pm_task import blocking_info

        p = make_project()
        a = make_task(p.name, subject="A")
        b = make_task(p.name, subject="B", depends_on=[{"depends_on_task": a.name}])
        self.assertEqual(blocking_info(b.name)["blocked_by"][0]["name"], a.name)
        self.assertEqual(blocking_info(a.name)["blocking"][0]["name"], b.name)
        b.append("task_links", {"link_type": "Relates To", "linked_task": b.name})
        with self.assertRaises(frappe.ValidationError):
            b.save()


class TestProjectDepth(FrappeTestCase):
    def test_clone_shifts_dates_and_keeps_hierarchy(self):
        from frappe_pm.frappe_pm.doctype.pm_project.pm_project import clone_project

        p = make_project(
            start_date="2026-01-05",
            end_date="2026-02-05",
            phases=[{"phase_name": "Design", "start_date": "2026-01-05", "end_date": "2026-01-20"}],
        )
        parent = make_task(
            p.name, subject="Parent", is_group=1, start_date="2026-01-05", due_date="2026-01-30"
        )
        make_task(
            p.name,
            subject="Child",
            parent_pm_task=parent.name,
            phase="Design",
            start_date="2026-01-06",
            due_date="2026-01-10",
        )
        new = frappe.get_doc("PM Project", clone_project(p.name, "Clone", "2026-03-05"))
        self.assertEqual(str(new.start_date), "2026-03-05")
        self.assertEqual(str(new.end_date), "2026-04-05")
        self.assertEqual(str(new.phases[0].end_date), "2026-03-20")
        self.assertEqual(new.cloned_from, p.name)
        child = frappe.get_all(
            "PM Task", {"project": new.name, "subject": "Child"}, ["parent_pm_task", "due_date", "phase"]
        )[0]
        self.assertEqual(str(child.due_date), "2026-03-10")
        self.assertEqual(child.phase, "Design")
        self.assertEqual(frappe.db.get_value("PM Task", child.parent_pm_task, "subject"), "Parent")

    def test_parent_cycle_blocked(self):
        a = make_project(project_name="Program A")
        b = make_project(project_name="Sub B", parent_project=a.name)
        a.parent_project = b.name
        with self.assertRaises(frappe.ValidationError):
            a.save()

    def test_favourite_toggle(self):
        from frappe_pm.frappe_pm.doctype.pm_project.pm_project import my_favourites, toggle_favourite

        p = make_project()
        self.assertEqual(toggle_favourite(p.name), 1)
        self.assertIn(p.name, my_favourites())
        self.assertEqual(toggle_favourite(p.name), 0)
        self.assertNotIn(p.name, my_favourites())

    def test_program_rollup(self):
        from frappe_pm.frappe_pm.doctype.pm_project.pm_project import program_rollup

        prog = make_project(project_name="Program")
        a = make_project(project_name="A", parent_project=prog.name, budget=1000)
        b = make_project(project_name="B", parent_project=a.name, budget=500)
        for proj, done in ((a, True), (b, False)):
            t = make_task(proj.name, estimated_hours=4)
            if done:
                t.status = "Completed"
                t.save()
        r = program_rollup(prog.name)
        self.assertEqual((r["projects"], r["total_tasks"], r["completed_tasks"]), (2, 2, 1))
        self.assertEqual(r["percent_complete"], 50)
        self.assertEqual(r["budget"], 1500)
        self.assertEqual(r["estimated_hours"], 8)
        b.reload()
        b.archive()
        self.assertEqual(program_rollup(prog.name)["projects"], 1)


class TestMilestoneProgressRiskReports(FrappeTestCase):
    def test_milestone_state(self):
        from frappe_pm.frappe_pm.report.pm_milestone_status.pm_milestone_status import milestone_state as ms

        self.assertEqual(ms("Pending", "2026-01-01", today="2026-02-01"), "Overdue")
        self.assertEqual(ms("Pending", "2026-02-05", today="2026-02-01"), "Due Soon")
        self.assertEqual(ms("Pending", "2026-03-01", today="2026-02-01"), "Upcoming")
        self.assertEqual(ms("Completed", "2026-01-01", "2026-01-05"), "Late")
        self.assertEqual(ms("Completed", "2026-01-05", "2026-01-01"), "Completed")

    def test_planned_percent(self):
        from frappe_pm.frappe_pm.report.pm_project_progress.pm_project_progress import planned_percent as pp

        self.assertEqual(pp("2026-01-01", "2026-01-11", today="2026-01-06"), 50.0)
        self.assertEqual(pp("2026-01-01", "2026-01-11", today="2025-12-01"), 0.0)
        self.assertEqual(pp("2026-01-01", "2026-01-11", today="2026-03-01"), 100.0)
        self.assertEqual(pp(None, None), 0.0)

    def test_reports_run(self):
        from frappe_pm.frappe_pm.report.pm_milestone_status.pm_milestone_status import execute as ms
        from frappe_pm.frappe_pm.report.pm_project_progress.pm_project_progress import execute as pr
        from frappe_pm.frappe_pm.report.pm_risk_issue_summary.pm_risk_issue_summary import execute as ri

        p = make_project(project_name="Report Project")
        frappe.get_doc(
            {
                "doctype": "PM Milestone",
                "milestone_name": "Alpha",
                "project": p.name,
                "due_date": "2020-01-01",
            }
        ).insert()
        frappe.get_doc(
            {
                "doctype": "PM Risk",
                "title": "Vendor",
                "project": p.name,
                "probability": "High",
                "impact": "High",
            }
        ).insert()
        frappe.get_doc(
            {"doctype": "PM Issue", "title": "Bug", "project": p.name, "priority": "Urgent"}
        ).insert()
        _c, rows, _m, _ch = ms({"project": p.name})
        self.assertEqual(rows[0]["state"], "Overdue")
        rows = pr({"project": p.name})[1]
        self.assertEqual(rows[0]["name"], p.name)
        r = ri({"project": p.name})[1][0]
        self.assertEqual(
            (r["open_risks"], r["high_risks"], r["open_issues"], r["urgent_issues"]), (1, 1, 1, 1)
        )

    def test_schedule_report_email(self):
        from frappe_pm.api import schedule_report_email

        name = schedule_report_email("PM Milestone Status", "a@example.com,b@example.com", "Weekly")
        doc = frappe.get_doc("Auto Email Report", name)
        self.assertEqual(doc.frequency, "Weekly")
        self.assertEqual(doc.report, "PM Milestone Status")
        with self.assertRaises(frappe.ValidationError):
            schedule_report_email("ToDo", "a@example.com")


class TestProfitabilityAndMilestoneBilling(FrappeTestCase):
    def test_revenue_and_profit(self):
        from frappe_pm.frappe_pm.report.pm_project_profitability.pm_project_profitability import (
            compute_revenue,
            profit_figures,
        )

        self.assertEqual(compute_revenue("Fixed Price", 1000, 5, 7), 1000)
        self.assertEqual(compute_revenue("Milestone", 1000, 5, 7), 5)
        self.assertEqual(compute_revenue("Time & Materials", 1000, 5, 7), 7)
        self.assertEqual(compute_revenue("Non-billable", 1000, 5, 7), 0)
        self.assertEqual(profit_figures(200, 150), (50, 25.0))
        self.assertEqual(profit_figures(0, 150), (-150, None))

    def test_billing_trigger_and_dependency(self):
        from frappe_pm.frappe_pm.report.pm_project_profitability.pm_project_profitability import execute

        p = make_project(project_name="Billing Project", billing_type="Milestone")
        a = frappe.get_doc(
            {"doctype": "PM Milestone", "milestone_name": "A", "project": p.name, "billing_amount": 500}
        ).insert()
        b = frappe.get_doc(
            {"doctype": "PM Milestone", "milestone_name": "B", "project": p.name, "depends_on": a.name}
        ).insert()
        self.assertEqual(a.billing_status, "Not Billable")
        b.status = "Completed"
        with self.assertRaises(frappe.ValidationError):
            b.save()
        a.status = "Completed"
        a.save()
        self.assertEqual(a.billing_status, "Ready to Bill")
        b.reload()
        b.status = "Completed"
        b.save()
        a.reload()
        a.billing_status = "Billed"
        a.save()
        self.assertEqual(a.billing_status, "Billed")
        a.depends_on = b.name
        with self.assertRaises(frappe.ValidationError):
            a.save()
        rows = execute({"project": p.name})[1]
        self.assertEqual(rows[0]["revenue"], 500)

    def test_dependency_cycle_helper(self):
        from frappe_pm.frappe_pm.doctype.pm_milestone.pm_milestone import has_cycle

        graph = {"B": "A", "C": "B"}
        self.assertTrue(has_cycle("A", "C", graph.get))
        self.assertFalse(has_cycle("D", "C", graph.get))


class TestEarnedValue(FrappeTestCase):
    def test_evm_figures(self):
        from frappe_pm.frappe_pm.report.pm_earned_value.pm_earned_value import earned_value, planned_percent

        self.assertEqual(planned_percent("2026-01-01", "2026-01-11", "2026-01-06"), 50.0)
        self.assertEqual(planned_percent("2026-01-01", "2026-01-11", "2025-12-01"), 0.0)
        self.assertEqual(planned_percent(None, None), 0.0)
        m = earned_value(10000, 50, 40, 5000)
        self.assertEqual((m["pv"], m["ev"], m["ac"]), (5000, 4000, 5000))
        self.assertEqual((m["cpi"], m["spi"]), (0.8, 0.8))
        self.assertEqual((m["eac"], m["etc"], m["vac"]), (12500.0, 7500.0, -2500.0))
        self.assertIsNone(earned_value(10000, 0, 0, 0)["cpi"])

    def test_expense_claim_updates_cost(self):
        p = make_project(project_name="Expense Project", budget=1000)

        def claim(amount, status="Draft"):
            return frappe.get_doc(
                {
                    "doctype": "PM Expense Claim",
                    "project": p.name,
                    "description": "Taxi",
                    "amount": amount,
                    "expense_date": "2026-12-04",
                    "status": status,
                }
            ).insert()

        draft = claim(120)
        self.assertEqual(frappe.db.get_value("PM Project", p.name, "actual_cost") or 0, 0)
        draft.status = "Approved"
        draft.save()
        self.assertEqual(frappe.db.get_value("PM Project", p.name, "actual_cost"), 120)
        self.assertEqual(draft.approved_by, "Administrator")
        with self.assertRaises(frappe.ValidationError):
            claim(0)
        draft.delete()
        self.assertEqual(frappe.db.get_value("PM Project", p.name, "actual_cost"), 0)


class TestInvoice(FrappeTestCase):
    def test_invoice_from_billable_time(self):
        from frappe_pm.frappe_pm.doctype.pm_invoice.pm_invoice import create_invoice

        p = make_project(project_name="Invoice Project")
        ts = frappe.get_doc(
            {
                "doctype": "PM Timesheet",
                "user": "Administrator",
                "time_logs": [
                    {
                        "project": p.name,
                        "from_time": "2026-03-02 09:00:00",
                        "to_time": "2026-03-02 11:00:00",
                        "billable": 1,
                        "billing_rate": 100,
                    },
                    {
                        "project": p.name,
                        "from_time": "2026-03-03 09:00:00",
                        "to_time": "2026-03-03 10:00:00",
                        "billable": 0,
                        "billing_rate": 100,
                    },
                    {
                        "project": p.name,
                        "from_time": "2026-03-04 09:00:00",
                        "to_time": "2026-03-04 10:30:00",
                        "billable": 1,
                        "billing_rate": 80,
                    },
                ],
            }
        ).insert()
        with self.assertRaises(frappe.ValidationError):
            create_invoice(p.name, "2026-03-01", "2026-03-31")  # timesheet not submitted yet
        ts.submit()
        name = create_invoice(p.name, "2026-03-01", "2026-03-31")
        inv = frappe.get_doc("PM Invoice", name)
        self.assertEqual((len(inv.items), inv.total_hours, inv.total_amount), (2, 3.5, 320))
        with self.assertRaises(frappe.ValidationError):
            create_invoice(p.name, "2026-03-01", "2026-03-31")  # already invoiced
        inv.status = "Issued"
        inv.save()
        inv.status = "Cancelled"
        inv.save()
        self.assertEqual(len(create_and_count(p.name)), 2)  # time released again


class TestPortalFilesAndNotifications(FrappeTestCase):
    def test_shared_files_and_notifications(self):
        from frappe_pm.portal import download_file, my_notifications, shared_files

        email = "pm-files-client@example.com"
        if not frappe.db.exists("User", email):
            u = frappe.get_doc(
                {"doctype": "User", "email": email, "first_name": "F", "send_welcome_email": 0}
            )
            u.append("roles", {"role": "PM Client"})
            u.insert(ignore_permissions=True)
        mine = frappe.get_doc(
            {"doctype": "PM Project", "project_name": "Files P", "members": [{"user": email}]}
        ).insert()
        other = frappe.get_doc({"doctype": "PM Project", "project_name": "Files Q"}).insert()

        def attach(project, name, shared):
            return frappe.get_doc(
                {
                    "doctype": "File",
                    "file_name": name,
                    "content": b"hello",
                    "attached_to_doctype": "PM Project",
                    "attached_to_name": project.name,
                    "is_private": 1,
                    "pm_shared_with_client": shared,
                }
            ).insert(ignore_permissions=True)

        shared = attach(mine, "plan.txt", 1)
        hidden = attach(mine, "internal.txt", 0)
        theirs = attach(other, "theirs.txt", 1)
        self.assertEqual([f.file_name for f in shared_files(mine.name)], ["plan.txt"])
        ms = frappe.get_doc({"doctype": "PM Milestone", "milestone_name": "M", "project": mine.name}).insert()
        ms.client_approval = "Awaiting Client"
        ms.save()
        frappe.set_user(email)
        try:
            subjects = [n.subject for n in my_notifications()]
            self.assertEqual(len(subjects), 2)
            self.assertTrue(any("plan.txt" in s for s in subjects))
            self.assertTrue(any("awaiting" in s for s in subjects))
            download_file(shared.name)
            for f in (hidden, theirs):
                with self.assertRaises(frappe.PermissionError):
                    download_file(f.name)
        finally:
            frappe.set_user("Administrator")


def create_and_count(project):
    from frappe_pm.frappe_pm.doctype.pm_invoice.pm_invoice import billable_rows

    return billable_rows(project, "2026-03-01", "2026-03-31")


class TestErpnextIntegration(FrappeTestCase):
    """CI runs plain Frappe, so these cover the graceful-degradation path."""

    def test_degrades_without_erpnext(self):
        from frappe_pm import erpnext

        if erpnext.installed():
            self.skipTest("ERPNext is installed; fallback path not applicable")
        self.assertEqual(erpnext.get_status(), {"installed": False, "enabled": False})
        self.assertEqual(erpnext.list_customers("a"), [])
        with self.assertRaises(frappe.ValidationError):
            erpnext.create_sales_invoice("does-not-matter")
        with self.assertRaises(frappe.ValidationError):
            erpnext.create_purchase_invoice("does-not-matter")


class TestReportingTrends(FrappeTestCase):
    def test_bucket_weeks(self):
        from frappe_pm.frappe_pm.report.pm_throughput_trend.pm_throughput_trend import bucket_weeks

        rows = bucket_weeks(
            ["2026-01-05", "2026-01-06"], ["2026-01-07", "2026-01-13"], today="2026-01-14", weeks=3
        )
        self.assertEqual(len(rows), 3)
        self.assertEqual([(r["created"], r["completed"]) for r in rows], [(0, 0), (2, 1), (0, 1)])
        self.assertEqual(rows[1]["net"], -1)

    def test_estimation_accuracy(self):
        from frappe_pm.frappe_pm.report.pm_estimation_accuracy.pm_estimation_accuracy import accuracy

        self.assertEqual(accuracy(10, 10), (100.0, "Accurate"))
        self.assertEqual(accuracy(10, 20), (200.0, "Over"))
        self.assertEqual(accuracy(10, 5), (50.0, "Under"))
        self.assertEqual(accuracy(0, 5), (None, "No Estimate"))

    def test_team_insight_is_supportive(self):
        from frappe_pm.frappe_pm.report.pm_team_insights.pm_team_insights import insight

        self.assertEqual(insight(15, 0), "Heavy load - consider rebalancing")
        self.assertEqual(insight(1, 3), "Has capacity for more work")
        self.assertEqual(insight(5, 1), "Healthy load")

    def test_trend_reports_run(self):
        from frappe_pm.frappe_pm.report.pm_estimation_accuracy.pm_estimation_accuracy import execute as ea
        from frappe_pm.frappe_pm.report.pm_team_insights.pm_team_insights import execute as ti
        from frappe_pm.frappe_pm.report.pm_throughput_trend.pm_throughput_trend import execute as tt

        p = make_project(project_name="Trend Project")
        t = make_task(p.name, estimated_hours=8)
        t.status = "Completed"
        t.save()
        for fn in (tt, ea, ti):
            cols, rows, _m, chart = fn({"project": p.name})
            self.assertTrue(cols)
            self.assertIn("data", chart)


class TestPeriodAndExecutiveReports(FrappeTestCase):
    def test_period_helpers(self):
        from frappe_pm.frappe_pm.report.pm_period_comparison.pm_period_comparison import (
            compare,
            pct_change,
            trend,
        )

        self.assertEqual(pct_change(15, 10), 50.0)
        self.assertIsNone(pct_change(5, 0))
        self.assertEqual(trend(5, 3), "Improving")
        self.assertEqual(trend(3, 5), "Declining")
        self.assertEqual(trend(3, 3), "Flat")
        tasks = [
            {"creation": "2026-01-14", "completed_on": "2026-01-14"},
            {"creation": "2026-01-02", "completed_on": None},
        ]
        logs = [{"from_time": "2026-01-13 09:00:00", "hours": 4}]
        rows = compare(tasks, logs, 7, today="2026-01-14")
        self.assertEqual((rows[0]["current"], rows[0]["previous"]), (1, 1))
        self.assertEqual(rows[2]["current"], 4)

    def test_executive_summary(self):
        from frappe_pm.frappe_pm.report.pm_executive_summary.pm_executive_summary import summarize

        projects = [
            {
                "status": "Active",
                "health": "Red",
                "percent_complete": 20,
                "budget": 100,
                "actual_cost": 50,
            },
            {
                "status": "Active",
                "health": "Green",
                "percent_complete": 60,
                "budget": 100,
                "actual_cost": 30,
            },
            {
                "status": "Completed",
                "health": "Green",
                "percent_complete": 100,
                "budget": 50,
                "actual_cost": 50,
            },
        ]
        s = {m: v for m, v, _n in summarize(projects, 3, 2)}
        self.assertEqual(s["Active Projects"], 2)
        self.assertEqual(s["At Risk (Red)"], 1)
        self.assertEqual(s["Average Progress %"], 40.0)
        self.assertEqual(s["Budget Used %"], 40.0)

    def test_reports_run(self):
        from frappe_pm.frappe_pm.report.pm_executive_summary.pm_executive_summary import execute as ex
        from frappe_pm.frappe_pm.report.pm_period_comparison.pm_period_comparison import execute as pc

        cols, rows, _m, chart = pc({"period": "Last 7 days"})
        self.assertEqual(len(rows), 3)
        out = ex({})
        self.assertEqual(len(out), 5)
        self.assertEqual(len(out[1]), 7)


class TestResourcePlanning(FrappeTestCase):
    def test_weekly_load_and_status(self):
        from frappe_pm.resources import load_status, week_starts, weekly_load

        weeks = week_starts("2026-03-02", "2026-03-15")
        self.assertEqual(len(weeks), 2)
        allocs = [
            {"allocation_percent": 60, "start_date": "2026-03-02", "end_date": "2026-03-15"},
            {"allocation_percent": 50, "start_date": "2026-03-09", "end_date": "2026-03-20"},
        ]
        self.assertEqual(weekly_load(allocs, weeks), [60, 110])
        self.assertEqual(load_status(110), "Over")
        self.assertEqual(load_status(85), "Full")
        self.assertEqual(load_status(30), "Available")

    def test_rate_card_fallback_and_reports(self):
        from frappe_pm.frappe_pm.report.pm_over_allocation.pm_over_allocation import execute as over
        from frappe_pm.frappe_pm.report.pm_resource_availability.pm_resource_availability import (
            execute as avail,
        )
        from frappe_pm.frappe_pm.report.pm_resource_capacity_calendar.pm_resource_capacity_calendar import (
            execute as cal,
        )
        from frappe_pm.resources import user_rates

        if not frappe.db.exists("PM Rate Card", "Senior Dev"):
            frappe.get_doc(
                {
                    "doctype": "PM Rate Card",
                    "role_name": "Senior Dev",
                    "billing_rate": 120,
                    "costing_rate": 70,
                }
            ).insert()
        if frappe.db.exists("PM Resource Profile", "Administrator"):
            frappe.db.set_value(
                "PM Resource Profile",
                "Administrator",
                {"rate_card": "Senior Dev", "billing_rate": 0, "costing_rate": 0},
            )
        else:
            frappe.get_doc(
                {"doctype": "PM Resource Profile", "user": "Administrator", "rate_card": "Senior Dev"}
            ).insert()
        self.assertEqual(user_rates("Administrator"), (120, 70))
        p = make_project()
        for pct in (70, 60):
            frappe.get_doc(
                {
                    "doctype": "PM Resource Allocation",
                    "user": "Administrator",
                    "project": p.name,
                    "start_date": nowdate(),
                    "end_date": add_days(nowdate(), 6),
                    "allocation_percent": pct,
                }
            ).insert()
        cols, rows = cal({})
        mine = [r for r in rows if r["user"] == "Administrator"][0]
        self.assertEqual(mine["w0"] + mine.get("w1", 0) >= 130, True)
        self.assertTrue(any(r["user"] == "Administrator" for r in over({})[1]))
        self.assertIsInstance(avail({"skill": "none-such"})[1], list)
