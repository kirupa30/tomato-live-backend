from pydantic import BaseModel


class RiderAvailabilityUpdate(BaseModel):
    is_online: bool