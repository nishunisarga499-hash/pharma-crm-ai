from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class HCP(Base):
    """Healthcare Provider (doctor), scoped per sales rep owner."""
    __tablename__ = "hcp"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("user.id"), nullable=True, index=True)
    name = Column(String, nullable=False, index=True)
    specialty = Column(String, nullable=True)
    hospital = Column(String, nullable=True)

    interactions = relationship(
        "Interaction", back_populates="hcp", cascade="all, delete-orphan"
    )
