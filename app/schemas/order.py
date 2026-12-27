from pydantic import BaseModel, Field


class OrderCreate(BaseModel):
    restaurant_id: int = Field(gt=0)
    total: float = Field(gt=0)