"""
Tool 1: Log Interaction
Takes free-text from the rep, asks the LLM to extract structured fields
(merging with any incomplete draft from the previous turn), validates dates,
checks required fields, and fills the form draft WITHOUT saving to the DB.
"""
import json
from sqlalchemy.orm import Session
from app.langgraph.llm import get_llm
from app.langgraph.state import CRMState
from app.langgraph.tools.compliance_checker import check_required_fields
from app.langgraph.utils import extract_json, get_today_ist, validate_iso_date

EXTRACTION_PROMPT = """You are a data extraction engine for a pharma CRM.
Today's date is {today} ({weekday}) in timezone Asia/Kolkata.
Resolve relative dates like "today", "yesterday", or "next Tuesday" against {today} and output YYYY-MM-DD.
Read the sales rep's note below and extract structured information.
{draft_block}
Return ONLY valid JSON (no markdown, no commentary) with exactly these keys:
{{
  "hcp_name": string or null,
  "specialty": string or null,
  "hospital": string or null,
  "date": string or null (ISO YYYY-MM-DD format if you can infer one, otherwise null),
  "interaction_type": string or null (e.g. "In-person", "Video call", "Phone call"),
  "topics": array of strings,
  "products": array of strings,
  "materials": array of strings,
  "sentiment": one of "Positive", "Neutral", "Negative", or null,
  "followup_required": boolean or null (return null if follow-up is not mentioned; return false only if explicitly no follow-up is needed),
  "followup_date": string or null (ISO YYYY-MM-DD format if you can infer one, otherwise null),
  "notes": string or null (anything else worth keeping)
}}

Rep's note:
\"\"\"{note}\"\"\"
"""

DRAFT_KEYS = [
    "hcp_name", "specialty", "hospital", "date", "interaction_type",
    "topics", "products", "materials", "sentiment",
    "followup_required", "followup_date", "notes",
]


def _merge_draft(existing: dict | None, new_data: dict) -> dict:
    """Keep previously filled draft values when the follow-up message only supplies missing fields."""
    if not existing:
        result = dict(new_data)
        result["followup_required"] = bool(result.get("followup_required"))
        return result
    merged = {}
    for key in DRAFT_KEYS:
        new_val = new_data.get(key)
        old_val = existing.get(key)
        if key in {"topics", "products", "materials"}:
            merged[key] = new_val if new_val else (old_val or [])
        elif key == "followup_required":
            merged[key] = new_val if isinstance(new_val, bool) else bool(old_val)
        else:
            merged[key] = new_val if new_val not in (None, "") else old_val
    return merged


def run(state: CRMState, db: Session) -> CRMState:
    today, weekday = get_today_ist()
    draft = state.get("draft_data")
    draft_block = ""
    if draft:
        draft_block = (
            "\nExisting incomplete draft (preserve these fields unless the rep corrects them; "
            'if follow-up is not mentioned in this note, return "followup_required": null):\n'
            f"{json.dumps(draft)}\n"
        )

    llm = get_llm()
    prompt = EXTRACTION_PROMPT.format(
        today=today,
        weekday=weekday,
        draft_block=draft_block,
        note=state["user_input"],
    )
    response = llm.invoke(prompt)
    raw_data = extract_json(response.content)

    if raw_data is None:
        state["interaction_data"] = draft
        state["result"] = {"error": "invalid_json"}
        state["reply"] = (
            "The AI model returned an invalid response while extracting details. "
            "Please try rephrasing your note."
        )
        return state

    # Normalize & validate ISO dates
    raw_data["date"] = validate_iso_date(raw_data.get("date"))
    raw_data["followup_date"] = validate_iso_date(raw_data.get("followup_date"))

    data = _merge_draft(draft, raw_data)
    # Never carry a DB record id onto a new chat draft
    data.pop("id", None)
    data.pop("hcp_id", None)

    if not any(data.get(k) for k in ("hcp_name", "date", "products", "topics", "notes")):
        state["interaction_data"] = draft
        state["result"] = {"error": "Could not extract structured data from that note."}
        state["reply"] = "I couldn't quite parse that. Could you rephrase the interaction details?"
        return state

    # Run required-field validation
    missing = check_required_fields(data)
    state["interaction_data"] = data
    if missing:
        state["result"] = {"status": "incomplete", "missing_fields": missing}
        state["reply"] = (
            "Almost there — I'm missing: " + ", ".join(missing) +
            ". Reply with those details and I'll fill them into the draft."
        )
        return state

    state["result"] = {"status": "draft", "interaction": data}
    state["reply"] = (
        "I've filled in the form with these details. "
        "Please review and click Save Interaction to save it."
    )
    return state
