import sqlite3
import unittest

from app import ApprovalStore, evaluate


class TravelTests(unittest.TestCase):
    def setUp(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        self.store = ApprovalStore(db)
        self.request = dict(scale=3, km=501, airfare=5000, state="KA", gstin="CEDAR-KA")

    def test_at_cap(self):
        self.assertEqual(self.store.submit("cedar", **self.request)["status"], "approved")

    def test_distance_boundary(self):
        self.request["km"] = 500
        self.assertEqual(self.store.submit("cedar", **self.request)["status"], "blocked")

    def test_wrong_registration(self):
        self.request["gstin"] = "MAPLE-KA"
        self.assertEqual(self.store.submit("cedar", **self.request)["status"], "blocked")

    def test_invalid_scale(self):
        with self.assertRaises(ValueError):
            evaluate("cedar", **dict(self.request, scale=8))

    def test_approval_resume(self):
        item = self.store.submit("cedar", **dict(self.request, airfare=5001))
        self.assertEqual(item["status"], "pending")
        result = self.store.decide("cedar", item["id"], "cedar-manager", "approved")
        self.assertEqual(result["status"], "approved")
        with self.assertRaises(ValueError):
            self.store.decide("cedar", item["id"], "cedar-manager", "rejected")

    def test_tenant_isolation_and_rejection(self):
        item = self.store.submit("cedar", **dict(self.request, airfare=5001))
        with self.assertRaises(ValueError):
            self.store.get("maple", item["id"])
        with self.assertRaises(ValueError):
            self.store.decide("cedar", item["id"], "maple-manager", "approved")
        self.assertEqual(self.store.decide("cedar", item["id"], "cedar-manager",
                                           "rejected")["status"], "rejected")
