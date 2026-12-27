
from sqlalchemy import Column, Integer, String, Float, ForeignKey
from app.db.database import Base

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id"), nullable=False)
    rider_id = Column(Integer, ForeignKey("riders.id"), nullable=True)
    status = Column(String(30), default="PLACED")
    total = Column(Float, nullable=False)
    idempotency_key = Column(String(100), unique=True, nullable=True)