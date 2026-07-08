"""
Tool 2: Edit Interaction
Parses instructions like "Change sentiment from neutral to positive"
and applies the update to the interaction currently in focus
(or the most recent interaction if none is specified).
"""
import json
import re
from sqlalchemy.orm import Session
from app.langgraph.llm import get_llm
from app.langgraph.state import CRMState
from app.services.interaction_service import (
    update_interaction, get_interaction, get_latest_interaction, to_out_dict,
)

EDITABLE_FIELDS = [
    "date", "interaction_type", "topics", "products", "materials",
    "sentiment", "summary", "notes", "followup_required", "followup_date",
]

PARSE_PROMPT = """You convert an edit instruction for a CRM interaction record into JSON.
Editable fields: date, interaction_type, topics (array), products (array),
materials (array), sentiment (Positive/Neutral/Negative), summary, notes,
followup_required (boolean), followup_date.

Return ONLY a JSON object mapping field name(s) to their new value(s), nothing else.
If the instruction doesn't map to a known field, return {{}}.

Instruction: "{instruction}"
"""


def _extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(json)?|```$", "", text, flags=re.MULTILINE).strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        text = match.group(0)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


def run(state: CRMState, db: Session) -> CRMState:
    llm = get_llm()
    prompt = PARSE_PROMPT.format(instruction=state["user_input"])
    response = llm.invoke(prompt)
    updates = _extract_json(response.content)
    updates = {k: v for k, v in updates.items() if k in EDITABLE_FIELDS}

    if not updates:
        state["result"] = {"error": "Could not understand what to change."}
        state["reply"] = "I couldn't tell what field you want changed. Try e.g. 'change sentiment to positive'."
        return state

    interaction_id = state.get("active_interaction_id")
    interaction = get_interaction(db, interaction_id) if interaction_id else None
    if not interaction:
        interaction = get_latest_interaction(db)

    if not interaction:
        state["result"] = {"error": "No interaction found to edit."}
        state["reply"] = "There's no logged interaction yet to edit."
        return state

    updated = update_interaction(db, interaction.id, updates)
    out = to_out_dict(updated)

    state["interaction_data"] = out
    state["result"] = {"status": "updated", "interaction": out, "changed_fields": list(updates.keys())}
    changed = ", ".join(updates.keys())
    state["reply"] = f"Updated {changed} for interaction #{updated.id}."
    return state
