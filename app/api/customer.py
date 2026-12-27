from app.core.dependencies import get_current_customer
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.customer import Customer
from app.schemas.customer import CustomerCreate
from app.core.security import hash_password

router = APIRouter(prefix="/api/customers", tags=["Customers"])


@router.post("/register")
def register_customer(
    customer: CustomerCreate,
    db: Session = Depends(get_db)
):
    existing_customer = db.query(Customer).filter(
        Customer.email == customer.email
    ).first()

    if existing_customer:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )
    existing_phone = db.query(Customer).filter(
    Customer.phone == customer.phone
    ).first()

    if existing_phone:
        raise HTTPException(
        status_code=400,
        detail="Phone number already registered"
    )

    new_customer = Customer(
        name=customer.name,
        email=customer.email,
        phone=customer.phone,
        password=hash_password(customer.password),
        delivery_latitude=customer.delivery_latitude,
        delivery_longitude=customer.delivery_longitude
    )

    db.add(new_customer)
    db.commit()
    db.refresh(new_customer)

    return {
        "message": "Customer registered successfully",
        "customer_id": new_customer.id,
        "name": new_customer.name,
        "email": new_customer.email
    }
@router.get("/me")
def get_customer_profile(
    current_customer: dict = Depends(get_current_customer)
):
    return {
        "message": "Authenticated customer",
        "customer_id": current_customer["sub"],
        "role": current_customer["role"]
    }