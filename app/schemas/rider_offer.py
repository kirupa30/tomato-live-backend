from pydantic import BaseModel
from typing import Literal


class RiderOfferResponse(BaseModel):
    offer_id: int
    order_id: int
    rider_id: int
    status: Literal["PENDING", "ACCEPTED", "REJECTED", "EXPIRED"]