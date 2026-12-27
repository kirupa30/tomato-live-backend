from app.api.eval import router as eval_router
from app.models.customer import Customer
from app.models.restaurant import Restaurant
from app.services.dispatch import calculate_eta
from app.api.payment import router as payment_router
from app.api.support import router as support_router
from app.db.database import SessionLocal
from app.models.order import Order
from app.models.rider_location import RiderLocation
import asyncio
from app.api.rider import router as rider_router
from app.api.restaurant import router as restaurant_router
from app.api.order import router as order_router
from app.api.auth import router as auth_router
from app.api.customer import router as customer_router
from fastapi import FastAPI
from app.db.database import engine, Base
import app.models
from fastapi import WebSocket, WebSocketDisconnect

app = FastAPI(title="TOMATO-LIVE")
app.include_router(customer_router)
app.include_router(auth_router)
app.include_router(order_router)
app.include_router(restaurant_router)
app.include_router(rider_router)
app.include_router(payment_router)
app.include_router(support_router)
app.include_router(eval_router)
# Create database tables
Base.metadata.create_all(bind=engine)

@app.get("/")
def home():
    return {"message": "TOMATO-LIVE Backend is running"}

@app.get("/db-test")
def database_test():
    try:
        with engine.connect() as connection:
            return {"message": "Database connected successfully!"}
    except Exception as e:
        return {"error": str(e)}

@app.websocket("/api/orders/{order_id}/track")
async def track_order(websocket: WebSocket, order_id: int):
    await websocket.accept()

    db = SessionLocal()

    try:
        while True:
            order = db.query(Order).filter(
                Order.id == order_id
            ).first()

            if not order:
                await websocket.send_json({
                    "error": "Order not found"
                })
                break

            rider_location = None

            if order.rider_id:
                rider_location = db.query(RiderLocation).filter(
                    RiderLocation.rider_id == order.rider_id
                ).order_by(
                    RiderLocation.recorded_at.desc()
                ).first()

            eta = None

            if order.rider_id and rider_location:
                customer = db.query(Customer).filter(
                    Customer.id == order.customer_id
                ).first()

                restaurant = db.query(Restaurant).filter(
                    Restaurant.id == order.restaurant_id
                ).first()

                if (
                    customer
                    and restaurant
                    and customer.delivery_latitude is not None
                    and customer.delivery_longitude is not None
                    and restaurant.latitude is not None
                    and restaurant.longitude is not None
                ):
                    eta = calculate_eta(
                        rider_latitude=rider_location.latitude,
                        rider_longitude=rider_location.longitude,
                        restaurant_latitude=restaurant.latitude,
                        restaurant_longitude=restaurant.longitude,
                        customer_latitude=customer.delivery_latitude,
                        customer_longitude=customer.delivery_longitude
                    )
            await websocket.send_json({
                "order_id": order.id,
                "status": order.status,
                "rider_id": order.rider_id,
                "latitude": rider_location.latitude if rider_location else None,
                "longitude": rider_location.longitude if rider_location else None,
                "eta": eta
            })

            await asyncio.sleep(5)

    except WebSocketDisconnect:
        print(f"Tracking disconnected for order {order_id}")

    finally:
        db.close()