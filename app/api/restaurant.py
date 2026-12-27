from app.core.dependencies import get_current_restaurant
from app.models.order import Order
from app.models.payment import Payment
from app.schemas.order_status import OrderStatusUpdate
from app.schemas.restaurant import RestaurantCreate
from app.core.security import hash_password
from app.core.dependencies import get_current_admin
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.restaurant import Restaurant

router = APIRouter(
    prefix="/api/restaurants",
    tags=["Restaurants"]
)


@router.post("/")
def create_restaurant(
    restaurant_data: RestaurantCreate,
    db: Session = Depends(get_db),
    current_admin: dict = Depends(get_current_admin)
):
    existing_restaurant = db.query(Restaurant).filter(
        Restaurant.email == restaurant_data.email
    ).first()

    if existing_restaurant:
        raise HTTPException(
            status_code=400,
            detail="Restaurant email already registered"
        )

    new_restaurant = Restaurant(
        name=restaurant_data.name,
        email=restaurant_data.email,
        phone=restaurant_data.phone,
        address=restaurant_data.address,
        latitude=restaurant_data.latitude,
        longitude=restaurant_data.longitude,
        password=hash_password(restaurant_data.password)
    )

    db.add(new_restaurant)
    db.commit()
    db.refresh(new_restaurant)

    return {
        "message": "Restaurant registered successfully",
        "restaurant_id": new_restaurant.id,
        "name": new_restaurant.name,
        "latitude": new_restaurant.latitude,
        "longitude": new_restaurant.longitude
    }


@router.get("/")
def get_restaurants(
    db: Session = Depends(get_db),
    current_admin: dict = Depends(get_current_admin)
):
    restaurants = db.query(Restaurant).all()

    return [
        {
            "id": restaurant.id,
            "name": restaurant.name,
            "email": restaurant.email,
            "address": restaurant.address,
            "latitude": restaurant.latitude,
            "longitude": restaurant.longitude
        }
        for restaurant in restaurants
    ]
@router.get("/orders")
def get_restaurant_orders(
    current_restaurant: dict = Depends(get_current_restaurant),
    db: Session = Depends(get_db)
):
    restaurant_id = int(current_restaurant["sub"])

    orders = db.query(Order).filter(
        Order.restaurant_id == restaurant_id
    ).all()

    return [
        {
            "id": order.id,
            "customer_id": order.customer_id,
            "status": order.status,
            "total": order.total,
            "rider_id": order.rider_id
        }
        for order in orders
    ]
@router.post("/orders/{order_id}/status")
def update_restaurant_order_status(
    order_id: int,
    status_update: OrderStatusUpdate,
    current_restaurant: dict = Depends(get_current_restaurant),
    db: Session = Depends(get_db)
):
    restaurant_id = int(current_restaurant["sub"])

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.restaurant_id == restaurant_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    allowed_transitions = {
        "PLACED": ["ACCEPTED"],
        "ACCEPTED": ["READY"]
    }

    if status_update.status not in allowed_transitions.get(order.status, []):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot change status from {order.status} to {status_update.status}"
        )

    if status_update.status == "ACCEPTED":
        payment = db.query(Payment).filter(
            Payment.order_id == order.id
        ).first()

        if not payment or payment.status != "SUCCESS":
            raise HTTPException(
                status_code=400,
                detail="Order cannot be accepted before successful payment"
            )

    order.status = status_update.status

    db.commit()
    db.refresh(order)

    return {
        "message": "Restaurant order status updated successfully",
        "order_id": order.id,
        "status": order.status
    }