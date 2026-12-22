"""
Tool 5: Compliance Checker
Verifies mandatory fields exist before an interaction is considered
loggable/complete. Used both standalone (via chat: "check compliance")
and internally by log_interaction before it saves.
"""
from sqlalchemy.orm import Session
from app.langgraph.state import CRMState
from app.services.interaction_service import get_interaction, to_out_dict

REQUIRED_FIELDS = {
    "hcp_name": "HCP Name",
    "date": "Date",
    "products": "Products Discussed",
}


def check_required_fields(data: dict) -> list[str]:
    """Return a list of human-readable missing field names."""
    missing = []
    for key, label in REQUIRED_FIELDS.items():
        value = data.get(key)
        if value is None or value == "" or value == []:
            missing.append(label)
    return missing


def run(state: CRMState, db: Session) -> CRMState:
    """
    Standalone invocation: checks the interaction currently in focus
    (active_interaction_id), or the most recently extracted interaction_data.
    """
    data = None
    interaction_id = state.get("active_interaction_id")

    if interaction_id:
        interaction = get_interaction(db, interaction_id, owner_id=state.get("owner_id"))
        if interaction:
            data = to_out_dict(interaction)

    if data is None:
        data = state.get("interaction_data") or state.get("draft_data")

    if not data:
        state["result"] = {"error": "No interaction to check."}
        state["reply"] = "I don't have an interaction in focus to run a compliance check on."
        return state

    missing = check_required_fields(data)
    state["result"] = {"missing_fields": missing, "compliant": len(missing) == 0}

    if missing:
        state["reply"] = "Please provide: " + ", ".join(missing) + "."
    else:
        state["reply"] = "This interaction is fully compliant — all mandatory fields are present."
    return state
