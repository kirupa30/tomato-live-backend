from pydantic import BaseModel, EmailStr

class LoginRequest(BaseModel):
    email: EmailStr
    password: str
class RiderLoginRequest(BaseModel):
    phone: str
    password: str
class RestaurantLoginRequest(BaseModel):
    email: EmailStr
    password: str