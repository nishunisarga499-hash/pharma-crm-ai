"""
Supervisor graph:

    START -> classifier -> (route) -> one of the six tool nodes -> END

The classifier asks the LLM which tool best matches the rep's message.
Each tool node is a thin wrapper that also receives the SQLAlchemy `db`
session via a closure, since LangGraph nodes only take `state`.
"""
import json
import re
from langgraph.graph import StateGraph, END
from sqlalchemy.orm import Session

from app.langgraph.state import CRMState
from app.langgraph.llm import get_llm
from app.langgraph.tools import (
    log_interaction,
    edit_interaction,
    search_interaction,
    suggest_followup,
    compliance_checker,
    generate_summary,
)

ACTIONS = [
    "log_interaction",
    "edit_interaction",
    "search_interaction",
    "suggest_followup",
    "compliance_check",
    "generate_summary",
    "general_chat",
]

CLASSIFIER_PROMPT = """You are the router for a pharma CRM assistant. Decide which single
action best matches the sales rep's message. Respond with ONLY one of these
exact labels, nothing else:

log_interaction     - the rep is describing/recounting a new HCP interaction to be saved
edit_interaction    - the rep wants to change/update/correct an existing record
search_interaction  - the rep wants to look up / find / list past interactions
suggest_followup    - the rep is asking what to do next / for follow-up suggestions
compliance_check    - the rep is asking whether a record is complete / compliant
generate_summary    - the rep wants an executive summary written
general_chat        - none of the above; just answer helpfully as a CRM assistant

Message: "{message}"

Label:"""


def _classify(user_input: str) -> str:
    llm = get_llm()
    response = llm.invoke(CLASSIFIER_PROMPT.format(message=user_input))
    label = response.content.strip().lower()
    label = re.sub(r"[^a-z_]", "", label)
    return label if label in ACTIONS else "general_chat"


def _general_chat_node(state: CRMState) -> CRMState:
    llm = get_llm(temperature=0.5)
    prompt = (
        "You are a helpful pharma CRM assistant embedded in a chat panel. "
        "Answer the rep's message naturally and briefly.\n\n"
        f"Message: {state['user_input']}"
    )
    response = llm.invoke(prompt)
    state["result"] = {}
    state["reply"] = response.content.strip()
    return state


def build_graph(db: Session):
    """Builds a fresh graph bound to this request's DB session."""

    graph = StateGraph(CRMState)

    def classifier_node(state: CRMState) -> CRMState:
        state["action"] = _classify(state["user_input"])
        return state

    # Wrap each tool so it receives the bound `db` session.
    graph.add_node("classifier", classifier_node)
    graph.add_node("log_interaction", lambda s: log_interaction.run(s, db))
    graph.add_node("edit_interaction", lambda s: edit_interaction.run(s, db))
    graph.add_node("search_interaction", lambda s: search_interaction.run(s, db))
    graph.add_node("suggest_followup", lambda s: suggest_followup.run(s, db))
    graph.add_node("compliance_check", lambda s: compliance_checker.run(s, db))
    graph.add_node("generate_summary", lambda s: generate_summary.run(s, db))
    graph.add_node("general_chat", _general_chat_node)

    graph.set_entry_point("classifier")

    graph.add_conditional_edges(
        "classifier",
        lambda state: state["action"],
        {
            "log_interaction": "log_interaction",
            "edit_interaction": "edit_interaction",
            "search_interaction": "search_interaction",
            "suggest_followup": "suggest_followup",
            "compliance_check": "compliance_check",
            "generate_summary": "generate_summary",
            "general_chat": "general_chat",
        },
    )

    for node in [
        "log_interaction", "edit_interaction", "search_interaction",
        "suggest_followup", "compliance_check", "generate_summary", "general_chat",
    ]:
        graph.add_edge(node, END)

    return graph.compile()


def run_agent(user_input: str, db: Session, active_interaction_id: int | None = None) -> CRMState:
    app = build_graph(db)
    initial_state: CRMState = {
        "user_input": user_input,
        "active_interaction_id": active_interaction_id,
    }
    final_state = app.invoke(initial_state)
    return final_state
