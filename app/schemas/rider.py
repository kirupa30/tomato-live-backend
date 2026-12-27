from pydantic import BaseModel, Field


class RiderCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=10, max_length=15)
    password: str = Field(min_length=8, max_length=100)
    capacity: int = Field(default=2, ge=1, le=5)
class RiderOrderStatusUpdate(BaseModel):
    status: str = Field(
        pattern="^(PICKED_UP|DELIVERED)$"
    )