"""Local decision desk for the corporate policy fixture."""
import sqlite3
from app import ApprovalStore
from ui_kit import Window, action, field, launch, panel, text


def create():
    win = Window("CEDAR  /  TRAVEL POLICY", "Trip authorization", "Corporate travel   /   Karnataka billing registration", "#265989", "#edf2f5", "#17334b")
    store = ApprovalStore(sqlite3.connect(":memory:"))
    form = panel(win.body, "Employee request")
    fare = field(form, "Requested fare · INR", "6200")
    distance = field(form, "Route distance · km", "720")
    form.addWidget(text("Employee scale  3     ·     Registration  CEDAR-KA"))
    ledger = panel(win.body, "Decision record", True)
    status = text("Awaiting review", "metric")
    reason = text("Submit the request to evaluate the employee allowance.")
    ledger.addWidget(status)
    ledger.addWidget(reason)
    ledger.addStretch()
    record = {}

    def submit():
        record.update(store.submit("cedar", scale=3, km=int(distance.text()),
                                   airfare=int(fare.text()), state="KA", gstin="CEDAR-KA"))
        status.setText(record["status"].title())
        reason.setText(f'{record["reason"]}. Employee allowance: INR {record["payload"]["cap"]:,}.')
        approve.setEnabled(record["status"] == "pending")
        win.feedback.setText("Request " + record["id"])

    def decide():
        record.update(store.decide("cedar", record["id"], "cedar-manager", "approved"))
        status.setText(record["status"].title())
        reason.setText("Manager authorization recorded for this request.")
        approve.setEnabled(False)

    action(form, "Evaluate request", lambda: win.attempt(submit))
    form.addStretch()
    approve = action(ledger, "Approve exception", lambda: win.attempt(decide))
    approve.setEnabled(False)
    return win


if __name__ == "__main__":
    launch(create)
