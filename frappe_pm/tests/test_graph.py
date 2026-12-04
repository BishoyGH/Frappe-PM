import unittest

from frappe_pm.graph import has_cycle


class TestCycle(unittest.TestCase):
    def test_no_cycle(self):
        self.assertFalse(has_cycle({"a": ["b"], "b": ["c"]}, "a"))

    def test_cycle(self):
        self.assertTrue(has_cycle({"a": ["b"], "b": ["c"], "c": ["a"]}, "a"))

    def test_self_loop(self):
        self.assertTrue(has_cycle({"a": ["a"]}, "a"))


class TestSchedule(unittest.TestCase):
    def test_critical_path(self):
        from frappe_pm.graph import critical_path

        tasks = {
            "a": {"duration": 2, "deps": []},
            "b": {"duration": 5, "deps": [("a", 0)]},
            "c": {"duration": 1, "deps": [("a", 0)]},
            "d": {"duration": 1, "deps": [("b", 0), ("c", 0)]},
        }
        slack = critical_path(tasks)
        self.assertEqual([n for n, s in slack.items() if s == 0], ["a", "b", "d"])
        self.assertEqual(slack["c"], 4)

    def test_forward_schedule(self):
        from frappe_pm.graph import forward_schedule

        tasks = {
            "a": {"start": 0, "duration": 3, "deps": []},
            "b": {"start": 1, "duration": 2, "deps": [("a", 1)]},
            "c": {"start": 10, "duration": 1, "deps": [("b", 0)]},
        }
        self.assertEqual(forward_schedule(tasks), {"b": 4})
