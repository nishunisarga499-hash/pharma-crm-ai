from pydantic import BaseModel


class HCPBase(BaseModel):
    name: str
    specialty: str | None = None
    hospital: str | None = None


class HCPCreate(HCPBase):
    pass


class HCPOut(HCPBase):
    id: int

    class Config:
        from_attributes = True
