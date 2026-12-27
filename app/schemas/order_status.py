from pydantic import BaseModel
from typing import Literal


class OrderStatusUpdate(BaseModel):
    status: Literal[
        "ACCEPTED",
        "READY",
        "PICKED_UP",
        "DELIVERED",
        "CANCELLED"
    ]