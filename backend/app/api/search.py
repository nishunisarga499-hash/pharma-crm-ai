from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.interaction_service import search_interactions, to_out_dict

router = APIRouter(tags=["search"])


@router.get("/search")
def search_endpoint(hcp_name: str | None = None, product: str | None = None, db: Session = Depends(get_db)):
    results = search_interactions(db, hcp_name=hcp_name, product=product)
    return {"count": len(results), "interactions": [to_out_dict(r) for r in results]}
