from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.langgraph.graph import run_agent

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest, db: Session = Depends(get_db)):
    """
    The AI Chat Panel posts here. The LangGraph supervisor classifies the
    message and routes it to the right tool (log/edit/search/follow-up/
    compliance/summary), then we return the reply plus any extracted data.
    """
    final_state = run_agent(
        user_input=payload.message,
        db=db,
        active_interaction_id=payload.active_interaction_id,
    )
    return ChatResponse(
        reply=final_state.get("reply", ""),
        action=final_state.get("action", "general_chat"),
        extracted_data=final_state.get("interaction_data"),
        result=final_state.get("result"),
    )
