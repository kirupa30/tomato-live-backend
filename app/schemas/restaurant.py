from pydantic import BaseModel, EmailStr


class RestaurantCreate(BaseModel):
    name: str
    email: EmailStr
    phone: str
    address: str
    latitude: float
    longitude: float
    password: str