from pydantic import BaseModel


class RiderOfferAccept(BaseModel):
    accepted: bool