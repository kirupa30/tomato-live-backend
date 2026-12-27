
import os
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.customer import Customer
from app.models.restaurant import Restaurant
from app.models.rider import Rider
from app.core.security import hash_password, create_access_token


router = APIRouter(prefix="/api/eval", tags=["Evaluation"])


class NearLocation(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class EvalActorsRequest(BaseModel):
    riders: int = Field(ge=0, le=500)
    restaurants: int = Field(ge=0, le=100)
    customers: int = Field(ge=0, le=500)
    near: NearLocation
    rider_capacity: int = Field(default=2, ge=1, le=5)


@router.post("/actors")
def create_eval_actors(
    request: EvalActorsRequest,
    db: Session = Depends(get_db)
):
    if os.getenv("ENABLE_EVAL_ENDPOINTS", "false").lower() != "true":
        raise HTTPException(
            status_code=404,
            detail="Evaluation endpoint is disabled"
        )

    result = {
        "riders": [],
        "restaurants": [],
        "customers": []
    }

    try:
        # Create customers
        for i in range(request.customers):
            unique_id = uuid.uuid4().hex

            customer = Customer(
                name=f"Eval Customer {i + 1}",
                email=f"customer-{unique_id}@tomato-live.test",
                phone=str(9000000000 + uuid.uuid4().int % 999999999),
                password=hash_password(uuid.uuid4().hex),
                delivery_latitude=request.near.lat,
                delivery_longitude=request.near.lng
            )

            db.add(customer)
            db.flush()

            token = create_access_token({
                "sub": str(customer.id),
                "role": "customer"
            })

            result["customers"].append({
                "id": customer.id,
                "token": token
            })

        # Create restaurants
        for i in range(request.restaurants):
            unique_id = uuid.uuid4().hex

            restaurant = Restaurant(
                name=f"Eval Restaurant {i + 1}",
                email=f"restaurant-{unique_id}@tomato-live.test",
                password=hash_password(uuid.uuid4().hex),
                phone=str(8000000000 + uuid.uuid4().int % 999999999),
                address="Evaluation Test Location",
                latitude=request.near.lat,
                longitude=request.near.lng
            )

            db.add(restaurant)
            db.flush()

            token = create_access_token({
                "sub": str(restaurant.id),
                "role": "restaurant"
            })

            result["restaurants"].append({
                "id": restaurant.id,
                "token": token
            })

        # Create riders
        for i in range(request.riders):
            rider = Rider(
                name=f"Eval Rider {i + 1}",
                phone=str(7000000000 + uuid.uuid4().int % 999999999),
                password=hash_password(uuid.uuid4().hex),
                is_available=True,
                is_online=True,
                latitude=request.near.lat,
                longitude=request.near.lng,
                capacity=request.rider_capacity
            )

            db.add(rider)
            db.flush()

            token = create_access_token({
                "sub": str(rider.id),
                "role": "rider"
            })

            result["riders"].append({
                "id": rider.id,
                "token": token,
                "capacity": rider.capacity
            })

        db.commit()
        return result

    except Exception:
        db.rollback()
        raise
