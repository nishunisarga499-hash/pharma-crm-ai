from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Interaction(Base):
    """A logged interaction between a pharma rep and an HCP."""
    __tablename__ = "interaction"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcp.id"), nullable=True)
    owner_id = Column(Integer, ForeignKey("user.id"), nullable=True, index=True)

    date = Column(String, nullable=True)  # ISO date string, e.g. "2026-07-08"
    interaction_type = Column(String, nullable=True)  # e.g. "In-person", "Video call"
    topics = Column(JSON, nullable=True)          # list[str]
    products = Column(JSON, nullable=True)        # list[str]
    materials = Column(JSON, nullable=True)       # list[str]
    sentiment = Column(String, nullable=True)      # Positive / Neutral / Negative
    summary = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)

    followup_required = Column(Boolean, default=False)
    followup_date = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    hcp = relationship("HCP", back_populates="interactions")
