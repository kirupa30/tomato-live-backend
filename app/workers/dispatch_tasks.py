from datetime import datetime, timedelta, timezone

from app.workers.celery_app import celery_app
from app.db.database import SessionLocal
from app.models import Order, Rider, RiderOffer, Restaurant
from app.models.rider_location import RiderLocation
from app.services.dispatch import find_nearest_rider


@celery_app.task(name="app.workers.dispatch_tasks.process_expired_offers")
def process_expired_offers():
    db = SessionLocal()

    try:
        current_time = datetime.now(timezone.utc)
                # Mark riders offline if no location update for 60 seconds
        online_riders = db.query(Rider).filter(
            Rider.is_online == True
        ).all()

        for rider in online_riders:
            latest_location = db.query(RiderLocation).filter(
                RiderLocation.rider_id == rider.id
            ).order_by(
                RiderLocation.recorded_at.desc()
            ).first()

            if not latest_location:
                rider.is_online = False
                rider.is_available = False
                continue

            last_ping = latest_location.recorded_at

            if last_ping.tzinfo is None:
                last_ping = last_ping.replace(tzinfo=timezone.utc)

            if (current_time - last_ping).total_seconds() > 60:
                rider.is_online = False
                rider.is_available = False

        expired_offers = db.query(RiderOffer).filter(
            RiderOffer.status == "PENDING",
            RiderOffer.expires_at <= current_time
        ).all()

        processed_orders = set()

        for offer in expired_offers:
            if offer.order_id in processed_orders:
                continue

            processed_orders.add(offer.order_id)
            offer.status = "EXPIRED"
            db.flush()

            order = db.query(Order).filter(
                Order.id == offer.order_id
            ).first()

            if not order or order.status != "READY":
                continue

            # Do not create another offer if one is already pending.
            pending_offer = db.query(RiderOffer).filter(
                RiderOffer.order_id == order.id,
                RiderOffer.status == "PENDING"
            ).first()

            if pending_offer:
                continue

            previous_offers = db.query(
                RiderOffer.rider_id
            ).filter(
                RiderOffer.order_id == order.id
            ).all()

            previous_rider_ids = {
                rider_id for (rider_id,) in previous_offers
            }

            riders = db.query(Rider).filter(
                Rider.is_online == True,
                Rider.is_available == True
            ).all()

            riders = [
                rider for rider in riders
                if rider.id not in previous_rider_ids
            ]

            next_rider = find_nearest_rider(
                11.2189,
                78.1677,
                riders
            )
            print("DEBUG - Expired offer:", offer.id)
            print("DEBUG - Previous riders:", previous_rider_ids)
            print("DEBUG - Available riders:", [r.id for r in riders])
            print("DEBUG - Selected rider:", next_rider.id if next_rider else None)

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

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

@celery_app.task(name="app.workers.dispatch_tasks.dispatch_order")
def dispatch_order(order_id: int):
    db = SessionLocal()

    try:
        # Lock the order to prevent duplicate dispatch
        order = db.query(Order).filter(
            Order.id == order_id
        ).with_for_update().first()

        if not order or order.status != "READY":
            return {"message": "Order not found or not READY"}

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == order.restaurant_id
        ).first()

        if not restaurant:
            return {"message": "Restaurant not found"}

        existing_offer = db.query(RiderOffer).filter(
            RiderOffer.order_id == order.id,
            RiderOffer.status == "PENDING"
        ).first()

        if existing_offer:
            return {"message": "A pending offer already exists"}

        previous_offers = db.query(RiderOffer.rider_id).filter(
            RiderOffer.order_id == order.id
        ).all()

        previous_rider_ids = {
            rider_id for (rider_id,) in previous_offers
        }

        # Lock available riders while checking their capacity
        riders = db.query(Rider).filter(
            Rider.is_online == True,
            Rider.is_available == True
        ).with_for_update().all()

        current_time = datetime.now(timezone.utc)

        eligible_riders = []

        for rider in riders:

            if rider.id in previous_rider_ids:
                continue

            # Count orders currently assigned to this rider
            active_orders = db.query(Order).filter(
                Order.rider_id == rider.id,
                Order.status.in_(["ASSIGNED", "PICKED_UP"])
            ).count()

            # Count unexpired pending offers as reserved capacity
            pending_offers = db.query(RiderOffer).filter(
                RiderOffer.rider_id == rider.id,
                RiderOffer.status == "PENDING",
                RiderOffer.expires_at > current_time
            ).count()

            used_capacity = active_orders + pending_offers

            if used_capacity < (rider.capacity or 2):
                eligible_riders.append(rider)

        nearest_rider = find_nearest_rider(
            restaurant_latitude=restaurant.latitude,
            restaurant_longitude=restaurant.longitude,
            riders=eligible_riders
        )

        if not nearest_rider:
            return {"message": "No available rider with free capacity nearby"}

        offer = RiderOffer(
            order_id=order.id,
            rider_id=nearest_rider.id,
            status="PENDING",
            created_at=current_time,
            expires_at=current_time + timedelta(seconds=30)
        )

        db.add(offer)
        db.commit()
        db.refresh(offer)

        return {
            "message": "Rider offer created successfully",
            "offer_id": offer.id,
            "order_id": order.id,
            "rider_id": nearest_rider.id,
            "status": offer.status
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
