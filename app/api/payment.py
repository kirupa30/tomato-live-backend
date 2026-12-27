import os
import hmac
import hashlib
import json

from fastapi import APIRouter, Depends, HTTPException, Request, Header, Body
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.order import Order
from app.models.payment import Payment

router = APIRouter(prefix="/api/payments", tags=["Payments"])


# Create a pending payment for an order
@router.post("/orders/{order_id}")
def create_payment(
    order_id: int,
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    payment = db.query(Payment).filter(
        Payment.order_id == order_id
    ).first()

    if payment:
        return {
            "message": "Payment already exists",
            "payment_id": payment.id,
            "status": payment.status
        }

    payment = Payment(
        order_id=order_id,
        amount=order.total,
        status="PENDING"
    )

    db.add(payment)
    db.commit()
    db.refresh(payment)

    return {
        "message": "Payment created",
        "payment_id": payment.id,
        "amount": float(payment.amount),
        "status": payment.status
    }


# Verify signed payment webhook

@router.post("/webhook")
async def payment_webhook(
    request: Request,
    payload: dict = Body(...),
    x_signature: str = Header(None, alias="X-Signature"),
    db: Session = Depends(get_db)
):
    secret = os.getenv("PAYMENT_WEBHOOK_SECRET", "whsec_aiopen_r2_test")
    print("WEBHOOK SECRET MATCH:", secret == "whsec_aiopen_r2_test")
    if not x_signature:
        raise HTTPException(status_code=401, detail="Missing signature")

    try:
        parts = dict(item.split("=", 1) for item in x_signature.split(","))
        timestamp = parts["t"]
        received_signature = parts["v1"]
    except (ValueError, KeyError):
        raise HTTPException(status_code=401, detail="Invalid signature format")

    body = await request.body()

    expected_signature = hmac.new(
        secret.encode(),
        timestamp.encode() + b"." + body,
        hashlib.sha256
    ).hexdigest()
    
    if not hmac.compare_digest(expected_signature, received_signature):
        raise HTTPException(status_code=401, detail="Invalid signature")

    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    if data.get("type") != "payment.succeeded":
        raise HTTPException(status_code=400, detail="Unsupported payment event")

    event_data = data.get("data", {})
    order_id = event_data.get("order_id")
    amount = event_data.get("amount")

    payment = db.query(Payment).filter(
        Payment.order_id == order_id
    ).with_for_update().first()

    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")

    if float(payment.amount) != float(amount if amount is not None else -1):
        raise HTTPException(status_code=400, detail="Payment amount mismatch")

    if payment.status == "SUCCESS":
        return {"message": "Webhook already processed", "status": "SUCCESS"}

    if payment.status != "PENDING":
        raise HTTPException(status_code=400, detail="Payment is not pending")

    payment.status = "SUCCESS"
    db.commit()

    return {
        "message": "Payment webhook processed",
        "order_id": payment.order_id,
        "status": payment.status
    }
