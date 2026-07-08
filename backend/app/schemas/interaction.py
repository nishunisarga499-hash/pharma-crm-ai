from pydantic import BaseModel
from datetime import datetime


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


class InteractionCreate(InteractionBase):
    pass


class InteractionUpdate(BaseModel):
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


class InteractionOut(BaseModel):
    id: int
    hcp_id: int | None = None
    hcp_name: str | None = None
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
