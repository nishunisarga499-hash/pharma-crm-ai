"""
Tool 1: Log Interaction
Takes free-text from the rep, asks the LLM to extract structured fields,
runs it through the compliance checker, and saves it to the database.
"""
import json
import re
from sqlalchemy.orm import Session
from app.langgraph.llm import get_llm
from app.langgraph.state import CRMState
from app.services.interaction_service import create_interaction, to_out_dict
from app.langgraph.tools.compliance_checker import check_required_fields

EXTRACTION_PROMPT = """You are a data extraction engine for a pharma CRM.
Read the sales rep's note below and extract structured information.

Return ONLY valid JSON (no markdown, no commentary) with exactly these keys:
{{
  "hcp_name": string or null,
  "specialty": string or null,
  "hospital": string or null,
  "date": string or null (ISO format if you can infer one, otherwise null),
  "interaction_type": string or null (e.g. "In-person", "Video call", "Phone call"),
  "topics": array of strings,
  "products": array of strings,
  "materials": array of strings,
  "sentiment": one of "Positive", "Neutral", "Negative", or null,
  "followup_required": boolean,
  "followup_date": string or null,
  "notes": string or null (anything else worth keeping)
}}

Rep's note:
\"\"\"{note}\"\"\"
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
    prompt = EXTRACTION_PROMPT.format(note=state["user_input"])
    response = llm.invoke(prompt)
    data = _extract_json(response.content)

    if not data:
        state["result"] = {"error": "Could not extract structured data from that note."}
        state["reply"] = "I couldn't quite parse that. Could you rephrase the interaction details?"
        return state

    # Run compliance check before saving
    missing = check_required_fields(data)
    if missing:
        state["interaction_data"] = data
        state["result"] = {"status": "incomplete", "missing_fields": missing}
        state["reply"] = (
            "Almost there — I'm missing: " + ", ".join(missing) +
            ". Could you provide that so I can log this interaction?"
        )
        return state

    interaction = create_interaction(db, data)
    out = to_out_dict(interaction)

    state["interaction_data"] = out
    state["result"] = {"status": "saved", "interaction": out}
    state["reply"] = "Interaction logged successfully."
    return state
