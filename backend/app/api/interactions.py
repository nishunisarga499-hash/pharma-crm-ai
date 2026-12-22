from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.schemas.interaction import InteractionCreate, InteractionUpdate, InteractionOut
from app.services.interaction_service import (
    create_interaction, update_interaction, get_interaction, to_out_dict,
)

router = APIRouter(tags=["interactions"])


@router.post("/interaction", response_model=InteractionOut)
def create_interaction_endpoint(
    payload: InteractionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Used by the structured form's Save button."""
    interaction = create_interaction(db, payload.model_dump(), owner_id=current_user.id)
    return to_out_dict(interaction)


@router.get("/interaction/{interaction_id}", response_model=InteractionOut)
def get_interaction_endpoint(
    interaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    interaction = get_interaction(db, interaction_id, owner_id=current_user.id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return to_out_dict(interaction)


@router.put("/interaction/{interaction_id}", response_model=InteractionOut)
def update_interaction_endpoint(
    interaction_id: int,
    payload: InteractionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    updates = payload.model_dump(exclude_unset=True)
    interaction = update_interaction(db, interaction_id, updates, owner_id=current_user.id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return to_out_dict(interaction)
