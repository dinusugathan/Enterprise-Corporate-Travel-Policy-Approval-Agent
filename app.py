"""Evaluate synthetic corporate travel policies and record manager decisions."""
import argparse
import json
import sqlite3
from contextlib import closing
from uuid import uuid4

# Currency amounts are integer INR. GSTIN labels are fictional fixtures.
POLICIES = {
    "cedar": {"caps": (4000, 4500, 5000, 6000, 7500, 9000, 11000),
              "gstins": {"KA": "CEDAR-KA", "KL": "CEDAR-KL"},
              "manager": "cedar-manager"},
    "maple": {"caps": (3000, 3500, 4000, 5000, 6000, 7000, 8500),
              "gstins": {"KA": "MAPLE-KA"}, "manager": "maple-manager"},
}


def evaluate(tenant, scale, km, airfare, state, gstin):
    if tenant not in POLICIES:
        raise ValueError("Unknown tenant")
    if type(scale) is not int or not 1 <= scale <= 7:
        raise ValueError("Scale must be an integer from 1 to 7")
    if type(km) is not int or type(airfare) is not int or min(km, airfare) <= 0:
        raise ValueError("Distance and airfare must be positive integers")
    policy = POLICIES[tenant]
    cap = policy["caps"][scale - 1]
    if km <= 500:
        return "blocked", "Air travel requires a route over 500 km", cap
    if state not in policy["gstins"] or policy["gstins"][state] != gstin:
        return "blocked", "Billing registration does not match tenant and state", cap
    if airfare > cap:
        return "pending", "Airfare exceeds the employee cap", cap
    return "approved", "Within policy", cap


class ApprovalStore:
    def __init__(self, connection):
        self.db = connection
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS requests (
            id TEXT PRIMARY KEY, tenant TEXT NOT NULL, payload TEXT NOT NULL,
            status TEXT NOT NULL, reason TEXT NOT NULL, manager TEXT)""")

    def submit(self, tenant, **request):
        status, reason, cap = evaluate(tenant, **request)
        request_id = str(uuid4())
        with self.db:
            self.db.execute("INSERT INTO requests VALUES (?, ?, ?, ?, ?, NULL)",
                            (request_id, tenant, json.dumps(dict(request, cap=cap)), status, reason))
        return self.get(tenant, request_id)

    def get(self, tenant, request_id):
        row = self.db.execute("SELECT * FROM requests WHERE tenant=? AND id=?",
                              (tenant, request_id)).fetchone()
        if row is None:
            raise ValueError("Request not found")
        result = dict(row)
        result["payload"] = json.loads(result["payload"])
        return result

    def decide(self, tenant, request_id, manager, decision):
        if not manager or POLICIES.get(tenant, {}).get("manager") != manager:
            raise ValueError("Manager is not assigned to this tenant")
        if decision not in {"approved", "rejected"}:
            raise ValueError("Invalid manager decision")
        with self.db:
            changed = self.db.execute(
                "UPDATE requests SET status=?, manager=? WHERE tenant=? AND id=? AND status='pending'",
                (decision, manager, tenant, request_id))
            if changed.rowcount != 1:
                raise ValueError("No pending request in this tenant")
        return self.get(tenant, request_id)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="travel.sqlite3")
    actions = parser.add_subparsers(dest="action", required=True)
    submit = actions.add_parser("submit")
    submit.add_argument("tenant")
    for field in ("scale", "km", "airfare"):
        submit.add_argument(field, type=int)
    submit.add_argument("state")
    submit.add_argument("gstin")
    decide = actions.add_parser("decide")
    for field in ("tenant", "request_id", "manager"):
        decide.add_argument(field)
    decide.add_argument("decision", choices=("approved", "rejected"))
    get = actions.add_parser("get")
    get.add_argument("tenant")
    get.add_argument("request_id")
    arguments = vars(parser.parse_args())
    action = arguments.pop("action")
    try:
        with closing(sqlite3.connect(arguments.pop("db"))) as connection:
            result = getattr(ApprovalStore(connection), action)(**arguments)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
