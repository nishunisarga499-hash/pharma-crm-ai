"""
Shared DB logic used by both the REST API and the LangGraph tools,
so behavior is always consistent no matter which path creates/edits data.
"""
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.models.hcp import HCP
from app.models.interaction import Interaction


def get_or_create_hcp(db: Session, name: str, specialty: str | None = None, hospital: str | None = None) -> HCP:
    if not name:
        name = "Unknown HCP"
    hcp = db.query(HCP).filter(HCP.name.ilike(name.strip())).first()
    if hcp:
        # Fill in missing fields if we now have more info
        if specialty and not hcp.specialty:
            hcp.specialty = specialty
        if hospital and not hcp.hospital:
            hcp.hospital = hospital
        db.commit()
        db.refresh(hcp)
        return hcp

    hcp = HCP(name=name.strip(), specialty=specialty, hospital=hospital)
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp


def create_interaction(db: Session, data: dict) -> Interaction:
    hcp = get_or_create_hcp(
        db,
        name=data.get("hcp_name") or "Unknown HCP",
        specialty=data.get("specialty"),
        hospital=data.get("hospital"),
    )
    interaction = Interaction(
        hcp_id=hcp.id,
        date=data.get("date"),
        interaction_type=data.get("interaction_type"),
        topics=data.get("topics") or [],
        products=data.get("products") or [],
        materials=data.get("materials") or [],
        sentiment=data.get("sentiment"),
        summary=data.get("summary"),
        notes=data.get("notes"),
        followup_required=bool(data.get("followup_required", False)),
        followup_date=data.get("followup_date"),
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def update_interaction(db: Session, interaction_id: int, updates: dict) -> Interaction | None:
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        return None
    for field, value in updates.items():
        if value is not None and hasattr(interaction, field):
            setattr(interaction, field, value)
    db.commit()
    db.refresh(interaction)
    return interaction


def get_interaction(db: Session, interaction_id: int) -> Interaction | None:
    return db.query(Interaction).filter(Interaction.id == interaction_id).first()


def get_latest_interaction(db: Session) -> Interaction | None:
    return db.query(Interaction).order_by(Interaction.id.desc()).first()


def search_interactions(db: Session, hcp_name: str | None = None, product: str | None = None, limit: int = 20):
    query = db.query(Interaction).join(HCP, isouter=True)
    if hcp_name:
        query = query.filter(HCP.name.ilike(f"%{hcp_name}%"))
    if product:
        # products stored as JSON list; do a simple text-based match
        query = query.filter(Interaction.products.isnot(None))
    results = query.order_by(Interaction.id.desc()).limit(limit).all()
    if product:
        results = [r for r in results if r.products and any(product.lower() in p.lower() for p in r.products)]
    return results


def to_out_dict(interaction: Interaction) -> dict:
    return {
        "id": interaction.id,
        "hcp_id": interaction.hcp_id,

        "hcp_name": interaction.hcp.name if interaction.hcp else None,
        "specialty": interaction.hcp.specialty if interaction.hcp else None,
        "hospital": interaction.hcp.hospital if interaction.hcp else None,

        "date": interaction.date,
        "interaction_type": interaction.interaction_type,

        "topics": interaction.topics or [],
        "products": interaction.products or [],
        "materials": interaction.materials or [],

        "sentiment": interaction.sentiment,

        "summary": interaction.summary,
        "notes": interaction.notes,

        "followup_required": interaction.followup_required,
        "followup_date": interaction.followup_date,

        "created_at": interaction.created_at,
    }
