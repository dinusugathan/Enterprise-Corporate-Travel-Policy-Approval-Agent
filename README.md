# Enterprise Corporate Travel Policy & Approval Agent

A portfolio implementation with two fictional corporate tenants, seven employee scales, state-specific billing registration checks, and a manager approval workflow. Policy evaluation returns a decision and the applicable fare cap. SQLite persists pending requests and commits a manager decision only once.

## Desktop walkthrough

These recordings show the local applications running with fictional data. Each screenshot pair shows the workspace before and after an action.

### Corporate policy approval

[![Screenshot of Corporate policy approval](media/policy-result.png)](media/policy-result.png)

[Watch the narrated MP4](https://raw.githubusercontent.com/dinusugathan/Enterprise-Corporate-Travel-Policy-Approval-Agent/main/media/policy.mp4) · [Starting screen](media/policy-start.png) · [Result screen](media/policy-result.png)

To run the desktop interface, install PyQt5 in your Python environment and launch it from this directory. Each window starts with a fresh sample session.

```sh
python -m pip install PyQt5
python desktop.py
```

## Run locally

Python 3.10 or newer. The CLI and tests use the standard library.

```bash
python app.py submit cedar 3 720 5200 KA CEDAR-KA
python app.py get cedar REQUEST_ID
python app.py decide cedar REQUEST_ID cedar-manager approved
python -m unittest -v
```

Use the returned request ID in the two follow-up commands. The default SQLite file is created in the working directory. Select another location with `--db` before the subcommand.

## Optional LangGraph workflow

Install with `python -m pip install -r requirements-graph.txt`. In the same Python process, the graph can pause and resume using an in-memory checkpoint.

```python
from uuid import uuid4
from langgraph.types import Command
from graph import build_graph

graph = build_graph()
config = {"configurable": {"thread_id": str(uuid4())}}
request = {"scale": 3, "km": 720, "airfare": 5200, "state": "KA", "gstin": "CEDAR-KA"}
print(graph.invoke({"tenant": "cedar", "request": request}, config))
print(graph.invoke(Command(resume={"manager": "cedar-manager", "status": "approved"}), config))
```

CLI identities are fixture labels supplied by the operator. A deployment requires authenticated identities and service-side tenant authorization. Billing codes and fare thresholds are synthetic.
