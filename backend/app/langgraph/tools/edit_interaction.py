"""
Tool 2: Edit Interaction
Parses instructions like "Change sentiment from neutral to positive"
and applies the update to the interaction currently in focus.
Never silently falls back to the latest record when none is selected.
"""
from sqlalchemy.orm import Session
from app.langgraph.llm import get_llm
from app.langgraph.state import CRMState
from app.langgraph.utils import extract_json, get_today_ist, validate_iso_date
from app.services.interaction_service import (
    update_interaction, get_interaction, to_out_dict,
)

EDITABLE_FIELDS = [
    "hcp_name", "specialty", "hospital",
    "date", "interaction_type", "topics", "products", "materials",
    "sentiment", "summary", "notes", "followup_required", "followup_date",
]

PARSE_PROMPT = """You convert an edit instruction for a CRM interaction record into JSON.
Today's date is {today} ({weekday}) in timezone Asia/Kolkata.
Resolve relative dates like "today", "tomorrow", or "next Tuesday" against {today} and output YYYY-MM-DD.
Editable fields: hcp_name, specialty, hospital, date (YYYY-MM-DD), interaction_type,
topics (array), products (array), materials (array), sentiment (Positive/Neutral/Negative),
summary, notes, followup_required (boolean), followup_date (YYYY-MM-DD).

To clear a field, set its value to null (or [] for array fields).
Return ONLY a JSON object mapping field name(s) to their new value(s), nothing else.
If the instruction doesn't map to a known field, return {{}}.

Instruction: "{instruction}"
"""


def run(state: CRMState, db: Session) -> CRMState:
    interaction_id = state.get("active_interaction_id")
    if not interaction_id:
        state["result"] = {"error": "no_active_interaction"}
        state["reply"] = (
            "Which interaction would you like to edit? "
            "Please select one from search results or open a saved record first."
        )
        return state

    interaction = get_interaction(db, interaction_id, owner_id=state.get("owner_id"))
    if not interaction:
        state["result"] = {"error": "interaction_not_found"}
        state["reply"] = (
            f"I couldn't find interaction #{interaction_id}. "
            "Which interaction would you like to edit?"
        )
        return state

    today, weekday = get_today_ist()
    llm = get_llm()
    prompt = PARSE_PROMPT.format(
        today=today,
        weekday=weekday,
        instruction=state["user_input"],
    )
    response = llm.invoke(prompt)
    parsed = extract_json(response.content)

    if parsed is None:
        state["result"] = {"error": "invalid_json"}
        state["reply"] = (
            "The AI model returned an invalid response while parsing your edit. "
            "Please try again, e.g. 'change sentiment to positive'."
        )
        return state

    updates = {k: v for k, v in parsed.items() if k in EDITABLE_FIELDS}

    # Validate ISO dates when a non-null date value is supplied
    for date_field in ("date", "followup_date"):
        if date_field in updates and updates[date_field] not in (None, ""):
            validated = validate_iso_date(updates[date_field])
            if validated is None:
                state["result"] = {"error": "invalid_date", "field": date_field}
                state["reply"] = (
                    f"The {date_field} value wasn't a valid ISO date (YYYY-MM-DD). "
                    "Please specify a clear date."
                )
                return state
            updates[date_field] = validated

    if not updates:
        state["result"] = {"error": "Could not understand what to change."}
        state["reply"] = "I couldn't tell what field you want changed. Try e.g. 'change sentiment to positive'."
        return state

    updated = update_interaction(db, interaction.id, updates, owner_id=state.get("owner_id"))
    out = to_out_dict(updated)

    state["interaction_data"] = out
    state["result"] = {"status": "updated", "interaction": out, "changed_fields": list(updates.keys())}
    changed = ", ".join(updates.keys())
    state["reply"] = f"Updated {changed} for interaction #{updated.id}."
    return state
