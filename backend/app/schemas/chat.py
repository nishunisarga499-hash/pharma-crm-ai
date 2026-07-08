from pydantic import BaseModel


class ChatRequest(BaseModel):
    message: str
    # Optional context so multi-turn edits/follow-ups know which interaction to act on
    active_interaction_id: int | None = None


class ChatResponse(BaseModel):
    reply: str
    action: str
    extracted_data: dict | None = None
    result: dict | None = None
