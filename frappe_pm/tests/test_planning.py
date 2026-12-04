import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from frappe_pm import planning
from frappe_pm.tests.test_core import make_project, make_task


def make_sprint(project, **kw):
    return frappe.get_doc(
        {
            "doctype": "PM Sprint",
            "sprint_name": kw.pop("sprint_name", "S1"),
            "project": project,
            "start_date": nowdate(),
            "end_date": add_days(nowdate(), 14),
            **kw,
        }
    ).insert()


class TestPlanning(FrappeTestCase):
    def setUp(self):
        self.p = make_project(project_name="Planning")
        self.s = make_sprint(self.p.name, capacity_points=5)

    def test_backlog_and_default_sprint(self):
        t = make_task(self.p.name, status="Backlog", story_points=3)
        r = planning.get_planning(self.p.name)
        self.assertEqual(r["sprint"], self.s.name)
        self.assertEqual([x.name for x in r["backlog"]], [t.name])
        self.assertEqual(r["capacity"], 5)

    def test_plan_into_sprint_and_back(self):
        t = make_task(self.p.name, status="Backlog", story_points=3)
        planning.move_task(t.name, self.s.name)
        t.reload()
        self.assertEqual((t.sprint, t.status), (self.s.name, "Open"))
        planning.move_task(t.name, None)
        t.reload()
        self.assertEqual((t.sprint, t.status), (None, "Backlog"))

    def test_over_capacity_flag(self):
        for i in range(2):
            t = make_task(self.p.name, subject=f"T{i}", story_points=3)
            planning.move_task(t.name, self.s.name)
        r = planning.get_planning(self.p.name, self.s.name)
        self.assertEqual(r["committed"], 6)
        self.assertTrue(r["over_capacity"])

    def test_reorder_persists(self):
        a, b, c = (make_task(self.p.name, subject=x, status="Backlog") for x in "abc")
        planning.reorder(self.p.name, None, [c.name, a.name, b.name])
        self.assertEqual(
            [x.name for x in planning.get_planning(self.p.name)["backlog"]], [c.name, a.name, b.name]
        )

    def test_move_with_position(self):
        a, b = (make_task(self.p.name, subject=x, status="Backlog") for x in "ab")
        c = make_task(self.p.name, subject="c", status="Backlog")
        planning.reorder(self.p.name, None, [a.name, b.name, c.name])
        planning.move_task(c.name, None, 0)
        self.assertEqual(planning.get_planning(self.p.name)["backlog"][0].name, c.name)

    def test_other_project_sprint_rejected(self):
        other = make_project(project_name="Other")
        t = make_task(other.name)
        with self.assertRaises(frappe.ValidationError):
            planning.move_task(t.name, self.s.name)

    def test_completed_sprint_rejected(self):
        done = make_sprint(self.p.name, sprint_name="Done", status="Completed")
        t = make_task(self.p.name)
        with self.assertRaises(frappe.ValidationError):
            planning.move_task(t.name, done.name)

    def test_board_columns(self):
        t1 = make_task(self.p.name, sprint=self.s.name, status="In Progress", story_points=2)
        make_task(self.p.name, subject="x", sprint=self.s.name, status="Backlog", story_points=1)
        board = planning.get_board(self.s.name)
        cols = {c["status"]: c for c in board["columns"]}
        self.assertEqual([t.name for t in cols["In Progress"]["tasks"]], [t1.name])
        self.assertEqual(cols["Open"]["points"], 1)
        self.assertEqual([c["status"] for c in board["columns"]], planning.BOARD_STATUSES)


class TestAgile(FrappeTestCase):
    def setUp(self):
        self.p = make_project(project_name="Agile")
        self.s = make_sprint(self.p.name, sprint_name="A1", capacity_points=10)

    def test_wip_limit_blocks_new_entries(self):
        self.p.append("wip_limits", {"status": "In Review", "wip_limit": 1})
        self.p.save()
        make_task(self.p.name, status="In Review")
        with self.assertRaises(frappe.ValidationError):
            make_task(self.p.name, subject="Second", status="In Review")
        other = make_task(self.p.name, subject="Third", status="Open")
        other.status = "In Review"
        with self.assertRaises(frappe.ValidationError):
            other.save()
        other.reload()
        other.status = "In Progress"
        other.save()

    def test_wip_limit_allows_editing_task_already_in_column(self):
        self.p.append("wip_limits", {"status": "In Progress", "wip_limit": 1})
        self.p.save()
        t = make_task(self.p.name, status="In Progress")
        t.priority = "High"
        t.save()

    def test_capacity_and_burnup_reports(self):
        from frappe_pm.frappe_pm.report.pm_sprint_burnup.pm_sprint_burnup import execute as burnup
        from frappe_pm.frappe_pm.report.pm_sprint_capacity.pm_sprint_capacity import execute as capacity

        t = make_task(self.p.name, sprint=self.s.name, story_points=4, estimated_hours=8)
        frappe.get_doc(
            {
                "doctype": "ToDo",
                "allocated_to": "Administrator",
                "reference_type": "PM Task",
                "reference_name": t.name,
                "description": "x",
            }
        ).insert(ignore_permissions=True)
        cols, rows, *_ = capacity({"sprint": self.s.name})
        mine = [r for r in rows if r["user"] == "Administrator"]
        self.assertEqual(mine[0]["committed_hours"], 8)
        cols, rows, *_ = burnup({"sprint": self.s.name})
        self.assertEqual(rows[0]["scope"], 4)
        self.assertEqual(rows[0]["completed"], 0)

    def test_bug_triage_queue_orders_untriaged_first(self):
        from frappe_pm.frappe_pm.report.pm_bug_triage_queue.pm_bug_triage_queue import execute

        make_task(self.p.name, subject="Sev", task_type="Bug", severity="Critical")
        make_task(self.p.name, subject="Raw", task_type="Bug")
        make_task(self.p.name, subject="Not a bug")
        _cols, rows = execute({"project": self.p.name})
        self.assertEqual([r["subject"] for r in rows], ["Raw", "Sev"])


class TestRoadmapAndFlow(FrappeTestCase):
    def test_roadmap_state_and_rows(self):
        from frappe_pm.frappe_pm.report.pm_roadmap.pm_roadmap import build_rows, roadmap_state

        self.assertEqual(roadmap_state(100, "2026-01-01", "2026-02-01"), "Done")
        self.assertEqual(roadmap_state(40, "2026-01-01", "2026-02-01"), "Overdue")
        self.assertEqual(roadmap_state(0, "2026-03-01", "2026-02-01"), "Not Started")
        tasks = [
            {"epic": "E1", "status": "Completed", "start_date": "2026-01-05", "due_date": "2026-01-10"},
            {"epic": "E1", "status": "Open", "start_date": "2026-01-08", "due_date": "2026-01-20"},
            {"epic": None, "status": "Open", "start_date": None, "due_date": None},
            {"epic": "E1", "status": "Cancelled", "start_date": None, "due_date": None},
        ]
        rows = build_rows(tasks, {"E1": {"label": "Brand"}}, "epic", today="2026-01-15")
        brand = [r for r in rows if r["label"] == "Brand"][0]
        self.assertEqual(
            (brand["tasks"], brand["percent"], str(brand["start"]), str(brand["end"])),
            (2, 50.0, "2026-01-05", "2026-01-20"),
        )
        self.assertEqual(len(rows), 2)

    def test_status_timeline(self):
        from frappe_pm.flow import first_reached, status_on, status_timeline

        tl = status_timeline(
            "2026-01-01",
            "Completed",
            [("2026-01-03", "Open", "In Progress"), ("2026-01-06", "In Progress", "Completed")],
        )
        self.assertIsNone(status_on(tl, "2025-12-31"))
        self.assertEqual(status_on(tl, "2026-01-02"), "Open")
        self.assertEqual(status_on(tl, "2026-01-04"), "In Progress")
        self.assertEqual(status_on(tl, "2026-02-01"), "Completed")
        self.assertEqual(str(first_reached(tl, "In Progress")), "2026-01-03")
        self.assertIsNone(first_reached(tl, "Blocked"))

    def test_cycle_time_math(self):
        from frappe_pm.frappe_pm.report.pm_cycle_time.pm_cycle_time import lead_and_cycle, percentile, stats

        self.assertEqual(lead_and_cycle("2026-01-01", "2026-01-11", "2026-01-05"), (10, 6))
        self.assertEqual(lead_and_cycle("2026-01-01", "2026-01-11", None), (10, None))
        self.assertEqual(percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 85), 9)
        self.assertIsNone(percentile([], 50))
        self.assertEqual(stats([2, 4, None])["avg"], 3.0)

    def test_swimlane_lanes(self):
        from frappe_pm.frappe_pm.report.pm_board_swimlanes.pm_board_swimlanes import build_lanes

        tasks = [
            {"name": "a", "status": "Open", "priority": "High"},
            {"name": "b", "status": "Completed", "priority": "High"},
            {"name": "c", "status": "Cancelled", "priority": "Low"},
        ]
        rows = build_lanes(tasks, lambda t: [t["priority"]])
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["Open"], rows[0]["Completed"], rows[0]["total"]), (1, 1, 2))

    def test_flow_reports_run(self):
        from frappe_pm.frappe_pm.report.pm_board_swimlanes.pm_board_swimlanes import execute as lanes
        from frappe_pm.frappe_pm.report.pm_cumulative_flow.pm_cumulative_flow import execute as cfd
        from frappe_pm.frappe_pm.report.pm_cycle_time.pm_cycle_time import execute as cycle
        from frappe_pm.frappe_pm.report.pm_roadmap.pm_roadmap import execute as roadmap

        p = make_project(project_name="Flow Project")
        e = frappe.get_doc({"doctype": "PM Epic", "epic_name": "Flow Epic", "project": p.name}).insert()
        r = frappe.get_doc(
            {"doctype": "PM Release", "version": "v9", "project": p.name, "release_date": nowdate()}
        ).insert()
        t = make_task(p.name, epic=e.name, release=r.name, status="Open")
        t.status = "In Progress"
        t.save()
        t.status = "Completed"
        t.save()
        for group in ("Epic", "Release"):
            _c, rows, *_ = roadmap({"project": p.name, "group_by": group})
            self.assertEqual(rows[0]["tasks"], 1)
        for group in ("Assignee", "Epic", "Priority"):
            _c, rows, *_ = lanes({"project": p.name, "group_by": group})
            self.assertEqual(rows[0]["Completed"], 1)
        _c, rows, *_ = cfd({"project": p.name, "days": 5})
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[-1]["Completed"], 1)
        cols, rows, _m, _ch, summary = cycle({"project": p.name})
        self.assertEqual(rows[0]["lead_days"], 0)
        self.assertEqual(summary[0]["value"], 1)
