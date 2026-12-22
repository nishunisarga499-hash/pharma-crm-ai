"""
Tool 6 (Bonus): Generate Executive Summary
Produces a polished, CRM-ready summary paragraph for the interaction
currently in focus.
"""
from sqlalchemy.orm import Session
from app.langgraph.llm import get_llm
from app.langgraph.state import CRMState
from app.services.interaction_service import (
    get_interaction, update_interaction, to_out_dict,
)

PROMPT = """Write a concise, professional executive summary (2-4 sentences) of this
pharma sales interaction, suitable for a CRM record. Do not use bullet points.

HCP: {hcp_name}
Date: {date}
Products discussed: {products}
Topics: {topics}
Sentiment: {sentiment}
Materials shared: {materials}
Follow-up required: {followup_required}
Notes: {notes}
"""


def run(state: CRMState, db: Session) -> CRMState:
    interaction_id = state.get("active_interaction_id")
    if not interaction_id:
        state["result"] = {"error": "no_active_interaction"}
        state["reply"] = (
            "Which interaction would you like me to summarize? "
            "Please select one from search results or open a saved record first."
        )
        return state

    interaction = get_interaction(db, interaction_id, owner_id=state.get("owner_id"))
    if not interaction:
        state["result"] = {"error": "interaction_not_found"}
        state["reply"] = (
            f"I couldn't find interaction #{interaction_id}. "
            "Which interaction would you like me to summarize?"
        )
        return state

    data = to_out_dict(interaction)
    llm = get_llm(temperature=0.3)
    prompt = PROMPT.format(
        hcp_name=data.get("hcp_name") or "Unknown",
        date=data.get("date") or "Unknown",
        products=", ".join(data.get("products") or []) or "None",
        topics=", ".join(data.get("topics") or []) or "None",
        sentiment=data.get("sentiment") or "Unknown",
        materials=", ".join(data.get("materials") or []) or "None",
        followup_required=data.get("followup_required"),
        notes=data.get("notes") or "None",
    )
    response = llm.invoke(prompt)
    summary_text = response.content.strip()

    updated = update_interaction(db, interaction.id, {"summary": summary_text}, owner_id=state.get("owner_id"))
    out = to_out_dict(updated)

    state["result"] = {"interaction_id": interaction.id, "summary": summary_text}
    state["interaction_data"] = out
    state["reply"] = summary_text
    return state
