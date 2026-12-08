"""Optional in-memory LangGraph implementation of the same policy workflow."""
from typing import TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from app import POLICIES, evaluate


class TravelState(TypedDict, total=False):
    tenant: str
    request: dict
    status: str
    reason: str
    cap: int
    manager: str


def check(state: TravelState):
    status, reason, cap = evaluate(state["tenant"], **state["request"])
    return {"status": status, "reason": reason, "cap": cap}


def approve(state: TravelState):
    prompt = {"tenant": state["tenant"], "cap": state["cap"], "reason": state["reason"]}
    while True:
        decision = interrupt(prompt)
        if (isinstance(decision, dict)
                and decision.get("manager") == POLICIES[state["tenant"]]["manager"]
                and decision.get("status") in ("approved", "rejected")):
            return {"status": decision["status"], "manager": decision["manager"]}
        prompt = dict(prompt, error="Provide the assigned manager and a valid decision")


def build_graph():
    builder = StateGraph(TravelState)
    builder.add_node("policy", check)
    builder.add_node("manager", approve)
    builder.add_edge(START, "policy")
    builder.add_conditional_edges("policy", lambda state: state["status"] == "pending",
                                  {True: "manager", False: END})
    builder.add_edge("manager", END)
    return builder.compile(checkpointer=MemorySaver())
