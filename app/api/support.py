from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.order import Order
from app.core.dependencies import get_current_customer

router = APIRouter(prefix="/api/support", tags=["Customer Support"])
class SupportRequest(BaseModel):
    order_id: int
    question: str

@router.get("/orders/{order_id}")
def get_order_support(
    order_id: int,
    current_customer: dict = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.customer_id == int(current_customer["sub"])
    ).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.status in ["DELIVERED", "CANCELLED"]:
        message = f"Your order is {order.status.lower()}."
    elif order.status in ["PLACED", "ACCEPTED"]:
        message = "Your order is being processed."
    elif order.status == "READY":
        message = "Your order is ready for pickup."
    elif order.status in ["PICKED_UP", "ASSIGNED"]:
        message = "Your order is on the way."
    else:
        message = "Your order status is being updated."

    if order.status in ["PLACED", "ACCEPTED"]:
        delay_status = "PROCESSING_DELAY"
    elif order.status == "READY":
        delay_status = "WAITING_FOR_PICKUP"
    elif order.status in ["PICKED_UP", "ASSIGNED"]:
        delay_status = "IN_TRANSIT"
    else:
        delay_status = "NO_ACTIVE_DELAY"

    return {
        "order_id": order.id,
        "status": order.status,
        "support_message": message,
        "delay_classification": delay_status
    }
@router.post("/ask")
def ask_support(
    request: SupportRequest,
    current_customer: dict = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == request.order_id,
        Order.customer_id == int(current_customer["sub"])
    ).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    question = request.question.lower()

    if "where" in question or "track" in question or "location" in question:
        if order.status in ["PICKED_UP", "ASSIGNED"]:
            answer = "Your order has been picked up or assigned and is on its way."
        elif order.status == "DELIVERED":
            answer = "Your order has already been delivered."
        else:
            answer = f"Your order is currently {order.status.lower()}. It has not been picked up yet."

    elif "late" in question or "delay" in question:
        if order.status in ["PLACED", "ACCEPTED"]:
            reason = "The restaurant is still processing your order."
        elif order.status == "READY":
            reason = "Your order is ready but waiting for rider pickup."
        elif order.status in ["PICKED_UP", "ASSIGNED"]:
            reason = "Your order is in transit."
        else:
            reason = f"Your order status is {order.status.lower()}."

        answer = f"Regarding your order delay: {reason}"

    else:
        answer = f"Your order #{order.id} currently has status {order.status}."

    return {
        "order_id": order.id,
        "question": request.question,
        "answer": answer,
        "status": order.status
    }