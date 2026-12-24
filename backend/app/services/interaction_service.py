"""
Shared DB logic used by both the REST API and the LangGraph tools,
so behavior is always consistent no matter which path creates/edits data.
"""
import re
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.hcp import HCP
from app.models.interaction import Interaction


def normalize_hcp_name(name: str) -> str:
    """Normalize doctor names so 'Dr. Sharma', 'Dr Sharma', and 'dr sharma' match."""
    if not name:
        return ""
    cleaned = name.replace(".", " ").lower()
    return re.sub(r"\s+", " ", cleaned).strip()


def _clean_optional_str(value):
    if value is None:
        return None
    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None
    return value


def get_or_create_hcp(
    db: Session,
    name: str,
    specialty: str | None = None,
    hospital: str | None = None,
    owner_id: int | None = None,
) -> HCP:
    display_name = (name or "").strip() or "Unknown HCP"
    target_norm = normalize_hcp_name(display_name)
    specialty = _clean_optional_str(specialty)
    hospital = _clean_optional_str(hospital)

    query = db.query(HCP)
    if owner_id is not None:
        query = query.filter(HCP.owner_id == owner_id)
    else:
        query = query.filter(HCP.owner_id.is_(None))

    token = target_norm.split()[-1] if target_norm else ""
    candidates = query.filter(func.lower(func.replace(HCP.name, ".", " ")).contains(token)).all()
    hcp = next((c for c in candidates if normalize_hcp_name(c.name) == target_norm), None)

    if hcp:
        # Fill in missing fields if we now have more info
        if specialty and not hcp.specialty:
            hcp.specialty = specialty
        if hospital and not hcp.hospital:
            hcp.hospital = hospital
        db.commit()
        db.refresh(hcp)
        return hcp

    hcp = HCP(owner_id=owner_id, name=display_name, specialty=specialty, hospital=hospital)
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp


def create_interaction(db: Session, data: dict, owner_id: int | None = None) -> Interaction:
    hcp = get_or_create_hcp(
        db,
        name=data.get("hcp_name") or "Unknown HCP",
        specialty=data.get("specialty"),
        hospital=data.get("hospital"),
        owner_id=owner_id,
    )
    interaction = Interaction(
        hcp_id=hcp.id,
        owner_id=owner_id,
        date=_clean_optional_str(data.get("date")),
        interaction_type=_clean_optional_str(data.get("interaction_type")),
        topics=data.get("topics") or [],
        products=data.get("products") or [],
        materials=data.get("materials") or [],
        sentiment=_clean_optional_str(data.get("sentiment")),
        summary=_clean_optional_str(data.get("summary")),
        notes=_clean_optional_str(data.get("notes")),
        followup_required=bool(data.get("followup_required", False)),
        followup_date=_clean_optional_str(data.get("followup_date")),
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


LIST_FIELDS = {"topics", "products", "materials"}
OPTIONAL_STR_FIELDS = {"date", "interaction_type", "sentiment", "summary", "notes", "followup_date"}


def update_interaction(
    db: Session,
    interaction_id: int,
    updates: dict,
    owner_id: int | None = None,
) -> Interaction | None:
    query = db.query(Interaction).filter(Interaction.id == interaction_id)
    if owner_id is not None:
        query = query.filter(Interaction.owner_id == owner_id)
    interaction = query.first()
    if not interaction:
        return None

    # Handle HCP-level updates (name, specialty, hospital) and allow clearing specialty/hospital.
    has_hcp_name = "hcp_name" in updates
    has_specialty = "specialty" in updates
    has_hospital = "hospital" in updates

    if has_hcp_name:
        new_name = _clean_optional_str(updates["hcp_name"])
        if new_name:
            current_norm = normalize_hcp_name(interaction.hcp.name) if interaction.hcp else ""
            if normalize_hcp_name(new_name) != current_norm or (
                owner_id is not None and (not interaction.hcp or interaction.hcp.owner_id != owner_id)
            ):
                hcp = get_or_create_hcp(
                    db,
                    name=new_name,
                    specialty=updates.get("specialty") if has_specialty else (
                        interaction.hcp.specialty if interaction.hcp else None
                    ),
                    hospital=updates.get("hospital") if has_hospital else (
                        interaction.hcp.hospital if interaction.hcp else None
                    ),
                    owner_id=owner_id,
                )
                interaction.hcp_id = hcp.id
                interaction.hcp = hcp

    if interaction.hcp and (has_specialty or has_hospital):
        # Never mutate a legacy/shared HCP owned by None or another user
        if owner_id is not None and interaction.hcp.owner_id != owner_id:
            cloned_hcp = get_or_create_hcp(
                db,
                name=interaction.hcp.name,
                specialty=updates["specialty"] if has_specialty else interaction.hcp.specialty,
                hospital=updates["hospital"] if has_hospital else interaction.hcp.hospital,
                owner_id=owner_id,
            )
            interaction.hcp_id = cloned_hcp.id
            interaction.hcp = cloned_hcp

        if has_specialty:
            interaction.hcp.specialty = _clean_optional_str(updates["specialty"])
        if has_hospital:
            interaction.hcp.hospital = _clean_optional_str(updates["hospital"])

    for field, value in updates.items():
        if field in {"hcp_name", "specialty", "hospital"}:
            continue
        if not hasattr(interaction, field):
            continue
        if field in LIST_FIELDS:
            setattr(interaction, field, value if isinstance(value, list) else [])
        elif field in OPTIONAL_STR_FIELDS:
            setattr(interaction, field, _clean_optional_str(value))
        elif field == "followup_required":
            setattr(interaction, field, bool(value))
        else:
            setattr(interaction, field, value)

    db.commit()
    db.refresh(interaction)
    return interaction


def get_interaction(db: Session, interaction_id: int, owner_id: int | None = None) -> Interaction | None:
    query = db.query(Interaction).filter(Interaction.id == interaction_id)
    if owner_id is not None:
        query = query.filter(Interaction.owner_id == owner_id)
    return query.first()


def get_latest_interaction(db: Session, owner_id: int | None = None) -> Interaction | None:
    query = db.query(Interaction)
    if owner_id is not None:
        query = query.filter(Interaction.owner_id == owner_id)
    return query.order_by(Interaction.id.desc()).first()


def search_interactions(
    db: Session,
    hcp_name: str | None = None,
    product: str | None = None,
    limit: int = 20,
    owner_id: int | None = None,
):
    query = db.query(Interaction).join(HCP, isouter=True)
    if owner_id is not None:
        query = query.filter(Interaction.owner_id == owner_id)
    if product:
        query = query.filter(Interaction.products.isnot(None))
    # Fetch ordered matches first, then apply normalized HCP and product filters BEFORE limit.
    results = query.order_by(Interaction.id.desc()).all()

    if hcp_name:
        target_norm = normalize_hcp_name(hcp_name)
        results = [
            r for r in results
            if r.hcp and target_norm in normalize_hcp_name(r.hcp.name)
        ]

    if product:
        product_lower = product.strip().lower()
        results = [
            r for r in results
            if r.products and any(product_lower in p.lower() for p in r.products)
        ]

    return results[:limit]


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
