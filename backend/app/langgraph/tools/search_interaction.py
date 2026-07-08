"""
Tool 3: Search Interaction
Parses queries like "Show all meetings with Dr Sharma" and returns
matching interactions from the database.
"""
import json
import re
from sqlalchemy.orm import Session
from app.langgraph.llm import get_llm
from app.langgraph.state import CRMState
from app.services.interaction_service import search_interactions, to_out_dict

PARSE_PROMPT = """Extract search filters from this request about CRM interactions.
Return ONLY JSON: {{"hcp_name": string or null, "product": string or null}}

Request: "{query}"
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
    prompt = PARSE_PROMPT.format(query=state["user_input"])
    response = llm.invoke(prompt)
    filters = _extract_json(response.content)

    hcp_name = filters.get("hcp_name")
    product = filters.get("product")

    results = search_interactions(db, hcp_name=hcp_name, product=product)
    out = [to_out_dict(r) for r in results]

    state["result"] = {"count": len(out), "interactions": out}

    if not out:
        state["reply"] = "No matching interactions found."
    else:
        who = hcp_name or product or "your search"
        state["reply"] = f"Found {len(out)} interaction(s) matching {who}."
    return state
