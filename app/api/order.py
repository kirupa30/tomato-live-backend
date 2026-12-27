from app.models.customer import Customer
from app import db
from app.models import restaurant
from app.models.customer import Customer
from app.models.rider_offer import RiderOffer
from datetime import datetime, timedelta, timezone
from app.models.rider import Rider
from app.schemas import customer, order
from app.services.dispatch import find_nearest_rider, calculate_eta
from app.schemas.order_status import OrderStatusUpdate
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.order import Order
from app.models.payment import Payment
from app.models.restaurant import Restaurant
from app.schemas.order import OrderCreate
from app.core.dependencies import (
    get_current_customer,
    get_current_admin,
    get_current_restaurant
)
from app.workers.dispatch_tasks import dispatch_order as dispatch_order_task
router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.post("/")
def create_order(
    order: OrderCreate,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    current_customer: dict = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    # Check whether this request was already processed
    existing_order = db.query(Order).filter(
        Order.idempotency_key == idempotency_key,
        Order.customer_id == int(current_customer["sub"])
    ).first()

    if existing_order:
        return {
            "message": "Order already exists",
            "id": existing_order.id,
            "status": existing_order.status,
            "total": existing_order.total
        }

    # Check whether the restaurant exists
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == order.restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )
    customer = db.query(Customer).filter(
        Customer.id == int(current_customer["sub"])
    ).first()

    if not customer:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    if customer.delivery_latitude is None or customer.delivery_longitude is None:
        raise HTTPException(
            status_code=400,
            detail="Customer delivery location is missing"
        )

    if restaurant.latitude is None or restaurant.longitude is None:
        raise HTTPException(
            status_code=400,
            detail="Restaurant location is missing"
        )
    # Create a new order
    new_order = Order(
        customer_id=int(current_customer["sub"]),
        restaurant_id=order.restaurant_id,
        total=order.total,
        status="PLACED",
        idempotency_key=idempotency_key
    )

    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    return {
        "message": "Order created successfully",
        "id": new_order.id,
        "status": new_order.status,
        "total": new_order.total
    }
@router.get("/{order_id}")
def get_order(
    order_id: int,
    current_customer: dict = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.customer_id == int(current_customer["sub"])
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return {
        "id": order.id,
        "status": order.status,
        "total": order.total,
        "restaurant_id": order.restaurant_id,
        "rider_id": order.rider_id
    }
@router.post("/{order_id}/status")
def update_order_status(
    order_id: int,
    status_update: OrderStatusUpdate,
    current_customer: dict = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.customer_id == int(current_customer["sub"])
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    allowed_transitions = {
            "PLACED": ["CANCELLED"]
    }

    if status_update.status not in allowed_transitions.get(order.status, []):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot change status from {order.status} to {status_update.status}"
        )
    order.status = status_update.status


    db.commit()
    db.refresh(order)

    return {
        "message": "Order status updated successfully",
        "id": order.id,
        "status": order.status
    }
@router.post("/{order_id}/dispatch", status_code=202)
def dispatch_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_restaurant)
):
    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )
    if order.restaurant_id != int(current_user["sub"]):
        raise HTTPException(
            status_code=403,
            detail="You can only dispatch orders from your own restaurant"
        )

    if order.status != "READY":
        raise HTTPException(
            status_code=400,
            detail="Order must be READY before dispatch"
        )

    dispatch_order_task.delay(order_id)

    return {
        "message": "Order dispatch added to background queue",
        "order_id": order_id,
        "status": "QUEUED"
    }