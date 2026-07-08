from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from app.database import Base


class HCP(Base):
    """Healthcare Provider (doctor)."""
    __tablename__ = "hcp"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    specialty = Column(String, nullable=True)
    hospital = Column(String, nullable=True)

    interactions = relationship(
        "Interaction", back_populates="hcp", cascade="all, delete-orphan"
    )
