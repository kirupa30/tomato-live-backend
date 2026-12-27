from app.models.rider_offer import RiderOffer
from app.models.restaurant import Restaurant
from app.core.dependencies import get_current_rider, get_current_admin
from app.core.security import hash_password
from app.schemas import rider
from app.services.dispatch import find_nearest_rider
from app.schemas.rider_offer_accept import RiderOfferAccept
from datetime import datetime, timezone, timedelta
from app.models.order import Order
from app.schemas.rider_location import RiderLocationUpdate
from app.models.rider_location import RiderLocation
from app.schemas.rider_availability import RiderAvailabilityUpdate
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.rider import Rider
from app.schemas.rider import RiderCreate, RiderOrderStatusUpdate

router = APIRouter(
    prefix="/api/riders",
    tags=["Riders"]
)


@router.post("/register")
def register_rider(
    rider: RiderCreate,
    db: Session = Depends(get_db),
    current_admin: dict = Depends(get_current_admin)
):
    existing_rider = db.query(Rider).filter(
        Rider.phone == rider.phone
    ).first()

    if existing_rider:
        raise HTTPException(
            status_code=400,
            detail="Rider phone number already registered"
        )

    new_rider = Rider(
        name=rider.name,
        phone=rider.phone,
        password=hash_password(rider.password),
        capacity=rider.capacity,
        is_available=True,
        is_online=False
    )

    db.add(new_rider)
    db.commit()
    db.refresh(new_rider)

    return {
        "message": "Rider registered successfully",
        "rider_id": new_rider.id,
        "name": new_rider.name,
        "capacity": new_rider.capacity
    }


@router.get("/")
def get_riders(
    db: Session = Depends(get_db),
    current_admin: dict = Depends(get_current_admin)
):
    riders = db.query(Rider).all()
    return [
        {
            "id": rider.id,
            "name": rider.name,
            "phone": rider.phone,
            "is_available": rider.is_available,
            "is_online": rider.is_online,
            "capacity": rider.capacity
        }
        for rider in riders
    ]
@router.patch("/{rider_id}/availability")
def update_rider_availability(
    rider_id: int,
    availability: RiderAvailabilityUpdate,
    db: Session = Depends(get_db),
    current_rider: dict = Depends(get_current_rider)
):
    if int(current_rider["sub"]) != rider_id:
        raise HTTPException(
            status_code=403,
            detail="You can only update your own availability"
        )
    rider = db.query(Rider).filter(
        Rider.id == rider_id
    ).first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found"
        )

    
    rider.is_online = availability.is_online
    rider.is_available = availability.is_online


    db.commit()
    db.refresh(rider)

    return {
        "message": "Rider availability updated successfully",
        "rider_id": rider.id,
        "is_online": rider.is_online
    }
@router.post("/{rider_id}/location")
def update_rider_location(
    rider_id: int,
    location: RiderLocationUpdate,
    db: Session = Depends(get_db),
    current_rider: dict = Depends(get_current_rider)
):
    if int(current_rider["sub"]) != rider_id:
        raise HTTPException(
            status_code=403,
            detail="You can only update your own location"
        )

    rider = db.query(Rider).filter(
        Rider.id == rider_id
    ).first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found"
        )

    rider.latitude = location.latitude
    rider.longitude = location.longitude

    rider.is_online = True
    rider.is_available = True

    new_location = RiderLocation(
        rider_id=rider_id,
        latitude=location.latitude,
        longitude=location.longitude
    )

    db.add(new_location)
    db.commit()

    return {
        "message": "Rider location updated successfully",
        "rider_id": rider.id,
        "latitude": rider.latitude,
        "longitude": rider.longitude
    }
@router.get("/{rider_id}/location")
def get_rider_location(
    rider_id: int,
    db: Session = Depends(get_db),
    current_rider: dict = Depends(get_current_rider)
):
    if int(current_rider["sub"]) != rider_id:
        raise HTTPException(
            status_code=403,
            detail="You can only view your own location"
        )
    rider = db.query(Rider).filter(
        Rider.id == rider_id
    ).first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found"
        )

    if rider.latitude is None or rider.longitude is None:
        raise HTTPException(
            status_code=404,
            detail="Rider location not available"
        )

    return {
        "rider_id": rider.id,
        "latitude": rider.latitude,
        "longitude": rider.longitude
    }
from app.models.rider_offer import RiderOffer
@router.get("/{rider_id}/offers")
def get_rider_offers(
    rider_id: int,
    db: Session = Depends(get_db),
    current_rider: dict = Depends(get_current_rider)
):
    if int(current_rider["sub"]) != rider_id:
        raise HTTPException(
            status_code=403,
            detail="You can only view your own offers"
        )

    rider = db.query(Rider).filter(Rider.id == rider_id).first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found"
        )

    offers = db.query(RiderOffer).filter(
        RiderOffer.rider_id == rider_id,
        RiderOffer.status == "PENDING"
    ).all()

    return {
        "offers": [
            {
                "offer_id": offer.id,
                "order_id": offer.order_id
            }
            for offer in offers
        ]
    }

@router.post("/{rider_id}/offers/{offer_id}/accept")
def respond_to_offer(
    rider_id: int,
    offer_id: int,
    response: RiderOfferAccept,
    db: Session = Depends(get_db),
    current_rider: dict = Depends(get_current_rider)
):
    try:
        # Verify rider ownership
        if int(current_rider["sub"]) != rider_id:
            raise HTTPException(
                status_code=403,
                detail="You can only respond to your own offers"
            )

        # Find offer
        offer = db.query(RiderOffer).filter(
            RiderOffer.id == offer_id,
            RiderOffer.rider_id == rider_id
        ).first()

        if not offer:
            raise HTTPException(
                status_code=404,
                detail="Offer not found"
            )

        # Lock the order to prevent simultaneous acceptance
        order = db.query(Order).filter(
            Order.id == offer.order_id
        ).with_for_update().first()

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        # Lock and refresh the offer
        offer = db.query(RiderOffer).filter(
            RiderOffer.id == offer_id,
            RiderOffer.rider_id == rider_id
        ).with_for_update().first()

        if not offer or offer.status != "PENDING":
            raise HTTPException(
                status_code=400,
                detail="Offer is no longer pending"
            )

        current_time = datetime.now(timezone.utc)

        # Check offer expiry
        if offer.expires_at and current_time > offer.expires_at:
            offer.status = "EXPIRED"
            db.commit()

            raise HTTPException(
                status_code=400,
                detail="Offer has expired"
            )

            if response.accepted:

                if order.status != "READY":
                    raise HTTPException(
                      status_code=400,
                      detail="Order is not available"
                    )

            # Lock rider to prevent simultaneous capacity checks
                rider = db.query(Rider).filter(
                    Rider.id == rider_id
                ).with_for_update().first()

                if not rider:
                    raise HTTPException(
                        status_code=404,
                        detail="Rider not found"
                    )

            # Count currently assigned active orders
                active_orders = db.query(Order).filter(
                    Order.rider_id == rider_id,
                    Order.status.in_(["ASSIGNED", "PICKED_UP"])
                ).count()

                # Count other unexpired pending offers
                pending_offers = db.query(RiderOffer).filter(
                    RiderOffer.rider_id == rider_id,
                    RiderOffer.status == "PENDING",
                    RiderOffer.id != offer.id,
                    RiderOffer.expires_at > current_time
                ).count()

                used_capacity = active_orders + pending_offers

                if used_capacity >= (rider.capacity or 2):
                    raise HTTPException(
                        status_code=400,
                        detail="Rider capacity is full"
                    )

                # Accept offer
                offer.status = "ACCEPTED"
                offer.accepted_at = current_time

                order.rider_id = rider_id
                order.status = "ASSIGNED"

        else:

            # Reject offer
            offer.status = "REJECTED"

            # Find restaurant coordinates
            restaurant = db.query(Restaurant).filter(
                Restaurant.id == order.restaurant_id
            ).first()

            if restaurant:

                # Find online and available riders
                riders = db.query(Rider).filter(
                    Rider.is_online == True,
                    Rider.is_available == True
                ).all()

                # Exclude riders who already received this order
                previous_offers = db.query(
                    RiderOffer.rider_id
                ).filter(
                    RiderOffer.order_id == order.id
                ).all()

                previous_rider_ids = {
                    previous_rider_id
                    for (previous_rider_id,) in previous_offers
                }

                riders = [
                    rider for rider in riders
                    if rider.id not in previous_rider_ids
                ]

                # Find next nearest rider
                next_rider = find_nearest_rider(
                    restaurant.latitude,
                    restaurant.longitude,
                    riders
                )

                if next_rider:
                    next_offer = RiderOffer(
                        order_id=order.id,
                        rider_id=next_rider.id,
                        status="PENDING",
                        created_at=current_time,
                        expires_at=current_time + timedelta(seconds=30)
                    )

                    db.add(next_offer)

        db.commit()

        return {
            "message": "Offer response recorded successfully",
            "offer_id": offer.id,
            "status": offer.status
        }

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise
@router.post("/{rider_id}/orders/{order_id}/status")
def update_rider_order_status(
    rider_id: int,
    order_id: int,
    status_update: RiderOrderStatusUpdate,
    db: Session = Depends(get_db),
    current_rider: dict = Depends(get_current_rider)
):
    if int(current_rider["sub"]) != rider_id:
        raise HTTPException(
            status_code=403,
            detail="You can only update your own orders"
        )

    order = db.query(Order).filter(
        Order.id == order_id
    ).with_for_update().first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if order.rider_id != rider_id:
        raise HTTPException(
            status_code=403,
            detail="This order is not assigned to you"
        )

    allowed_transitions = {
        "ASSIGNED": ["PICKED_UP"],
        "PICKED_UP": ["DELIVERED"]
    }

    if status_update.status not in allowed_transitions.get(
        order.status, []
    ):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot change status from {order.status} to {status_update.status}"
        )

    order.status = status_update.status

    db.commit()
    db.refresh(order)

    return {
        "message": "Order status updated successfully",
        "order_id": order.id,
        "status": order.status
    }