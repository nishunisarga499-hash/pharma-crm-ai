from typing import TypedDict, Optional


class CRMState(TypedDict, total=False):
    # raw text the rep typed into the chat panel
    user_input: str

    # id of the interaction currently "in focus" (for edit/search/followup/summary),
    # passed in from the frontend so multi-turn conversations know context
    active_interaction_id: Optional[int]

    # id of the logged-in rep, used to isolate records per user
    owner_id: Optional[int]

    # incomplete draft carried from the previous turn so missing fields can be filled in
    draft_data: Optional[dict]

    # data extracted by the LLM (e.g. from Log Interaction)
    interaction_data: dict

    # human-readable summary text (used by generate_summary / log_interaction)
    summary: str

    # which tool the classifier decided to run
    action: str

    # structured result returned by whichever tool ran
    result: dict

    # final natural-language reply shown in the chat panel
    reply: str
