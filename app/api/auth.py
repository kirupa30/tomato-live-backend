from app.models.restaurant import Restaurant
from app.schemas.auth import RestaurantLoginRequest
from app.models.admin import Admin
from app.models.rider import Rider
from app.schemas.auth import RiderLoginRequest
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.customer import Customer
from app.schemas.auth import LoginRequest
from app.core.security import verify_password, create_access_token

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login")
def customer_login(
    login: LoginRequest,
    db: Session = Depends(get_db)
):
    customer = db.query(Customer).filter(
        Customer.email == login.email
    ).first()

    if not customer:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not verify_password(login.password, customer.password):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token({
        "sub": str(customer.id),
        "role": "customer"
    })

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer"
    }
@router.post("/rider/login")
def rider_login(
    login: RiderLoginRequest,
    db: Session = Depends(get_db)
):
    rider = db.query(Rider).filter(
        Rider.phone == login.phone
    ).first()

    if not rider or not verify_password(login.password, rider.password):
        raise HTTPException(
            status_code=401,
            detail="Invalid phone number or password"
        )

    access_token = create_access_token({
        "sub": str(rider.id),
        "role": "rider"
    })

    return {
        "message": "Rider login successful",
        "access_token": access_token,
        "token_type": "bearer"
    }
@router.post("/admin/login")
def admin_login(
    login: LoginRequest,
    db: Session = Depends(get_db)
):
    admin = db.query(Admin).filter(
        Admin.email == login.email
    ).first()

    if not admin or not verify_password(login.password, admin.password):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token({
        "sub": str(admin.id),
        "role": "admin"
    })

    return {
        "message": "Admin login successful",
        "access_token": access_token,
        "token_type": "bearer"
    }
@router.post("/restaurant/login")
def restaurant_login(
    login: RestaurantLoginRequest,
    db: Session = Depends(get_db)
):
    restaurant = db.query(Restaurant).filter(
        Restaurant.email == login.email
    ).first()

    if not restaurant or not verify_password(
        login.password, restaurant.password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token({
        "sub": str(restaurant.id),
        "role": "restaurant"
    })

    return {
        "message": "Restaurant login successful",
        "access_token": access_token,
        "token_type": "bearer"
    }