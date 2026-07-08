"""
Tool 4: Suggest Follow-up
Given the interaction currently in focus, asks the LLM to propose
concrete next actions for the pharma rep.
"""
from sqlalchemy.orm import Session
from app.langgraph.llm import get_llm
from app.langgraph.state import CRMState
from app.services.interaction_service import get_interaction, get_latest_interaction, to_out_dict

PROMPT = """You are a pharma CRM assistant. Based on this interaction, suggest 2-4
concrete next actions for the sales representative. Return them as a short
bulleted list, each starting with "•". Be specific and practical.

Interaction:
HCP: {hcp_name}
Products discussed: {products}
Topics: {topics}
Sentiment: {sentiment}
Materials shared: {materials}
Notes: {notes}
"""


def run(state: CRMState, db: Session) -> CRMState:
    interaction_id = state.get("active_interaction_id")
    interaction = get_interaction(db, interaction_id) if interaction_id else None
    if not interaction:
        interaction = get_latest_interaction(db)

    if not interaction:
        state["result"] = {"error": "No interaction available."}
        state["reply"] = "There's no logged interaction yet to base a follow-up on."
        return state

    data = to_out_dict(interaction)
    llm = get_llm(temperature=0.4)
    prompt = PROMPT.format(
        hcp_name=data.get("hcp_name") or "Unknown",
        products=", ".join(data.get("products") or []) or "None",
        topics=", ".join(data.get("topics") or []) or "None",
        sentiment=data.get("sentiment") or "Unknown",
        materials=", ".join(data.get("materials") or []) or "None",
        notes=data.get("notes") or "None",
    )
    response = llm.invoke(prompt)
    suggestions = response.content.strip()

    state["result"] = {"interaction_id": interaction.id, "suggestions": suggestions}
    state["reply"] = suggestions
    return state
