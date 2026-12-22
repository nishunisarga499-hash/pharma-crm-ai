"""
Tool 3: Search Interaction
Parses queries like "Show all meetings with Dr Sharma" and returns
matching interactions from the database, formatted in the chat reply.
"""
from sqlalchemy.orm import Session
from app.langgraph.llm import get_llm
from app.langgraph.state import CRMState
from app.langgraph.utils import extract_json
from app.services.interaction_service import search_interactions, to_out_dict

PARSE_PROMPT = """Extract search filters from this request about CRM interactions.
Return ONLY JSON: {{"hcp_name": string or null, "product": string or null}}

Request: "{query}"
"""


def _format_results(out: list[dict], who: str) -> str:
    lines = [f"Found {len(out)} interaction(s) matching {who}:"]
    for item in out:
        products = ", ".join(item.get("products") or []) or "—"
        date_str = item.get("date") or "No date"
        sentiment = item.get("sentiment") or "—"
        hcp = item.get("hcp_name") or "Unknown HCP"
        lines.append(f"• #{item['id']} — {hcp} | {date_str} | {products} | {sentiment}")
    return "\n".join(lines)


def run(state: CRMState, db: Session) -> CRMState:
    llm = get_llm()
    prompt = PARSE_PROMPT.format(query=state["user_input"])
    response = llm.invoke(prompt)
    filters = extract_json(response.content)

    if filters is None:
        state["result"] = {"error": "invalid_json"}
        state["reply"] = (
            "The AI model returned an invalid response while parsing your search. "
            "Please try again."
        )
        return state

    hcp_name = filters.get("hcp_name")
    product = filters.get("product")

    results = search_interactions(
        db,
        hcp_name=hcp_name,
        product=product,
        owner_id=state.get("owner_id"),
    )
    out = [to_out_dict(r) for r in results]

    state["result"] = {"count": len(out), "interactions": out}

    if not out:
        state["reply"] = "No matching interactions found."
    else:
        who = hcp_name or product or "your search"
        state["reply"] = _format_results(out, who)
    return state
