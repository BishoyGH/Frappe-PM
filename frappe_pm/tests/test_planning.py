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
