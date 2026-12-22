from pydantic import BaseModel, field_validator
from datetime import datetime
from app.langgraph.utils import validate_iso_date


def _validate_optional_iso_date(v: str | None) -> str | None:
    if v is None or v == "":
        return None
    validated = validate_iso_date(v)
    if validated is None:
        raise ValueError("Date must be in ISO format YYYY-MM-DD")
    return validated


class InteractionBase(BaseModel):
    hcp_name: str
    specialty: str | None = None
    hospital: str | None = None
    date: str | None = None
    interaction_type: str | None = None
    topics: list[str] = []
    products: list[str] = []
    materials: list[str] = []
    sentiment: str | None = None
    summary: str | None = None
    notes: str | None = None
    followup_required: bool = False
    followup_date: str | None = None

    @field_validator("date", "followup_date", mode="before")
    @classmethod
    def check_iso_dates(cls, v):
        return _validate_optional_iso_date(v)


class InteractionCreate(InteractionBase):
    pass


class InteractionUpdate(BaseModel):
    hcp_name: str | None = None
    specialty: str | None = None
    hospital: str | None = None
    date: str | None = None
    interaction_type: str | None = None
    topics: list[str] | None = None
    products: list[str] | None = None
    materials: list[str] | None = None
    sentiment: str | None = None
    summary: str | None = None
    notes: str | None = None
    followup_required: bool | None = None
    followup_date: str | None = None

    @field_validator("date", "followup_date", mode="before")
    @classmethod
    def check_iso_dates(cls, v):
        return _validate_optional_iso_date(v)


class InteractionOut(BaseModel):
    id: int
    hcp_id: int | None = None
    hcp_name: str | None = None
    specialty: str | None = None
    hospital: str | None = None
    date: str | None = None
    interaction_type: str | None = None
    topics: list[str] | None = []
    products: list[str] | None = []
    materials: list[str] | None = []
    sentiment: str | None = None
    summary: str | None = None
    notes: str | None = None
    followup_required: bool = False
    followup_date: str | None = None
    created_at: datetime | None = None

    class Config:
        from_attributes = True
