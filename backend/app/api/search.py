from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.services.interaction_service import search_interactions, to_out_dict

router = APIRouter(tags=["search"])


@router.get("/search")
def search_endpoint(
    hcp_name: str | None = None,
    product: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = search_interactions(
        db,
        hcp_name=hcp_name,
        product=product,
        owner_id=current_user.id,
    )
    return {"count": len(results), "interactions": [to_out_dict(r) for r in results]}
