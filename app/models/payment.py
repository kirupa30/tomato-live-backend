
from sqlalchemy import Column, Integer, String, ForeignKey, Numeric
from app.db.database import Base

class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), unique=True, nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    status = Column(String(30), default="PENDING")
    provider_payment_id = Column(String(100), unique=True, nullable=True)
