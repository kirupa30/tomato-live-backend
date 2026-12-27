import os
from celery import Celery
from dotenv import load_dotenv

load_dotenv()

REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://localhost:6379/0"
)

celery_app = Celery(
    "tomato_live",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.workers.dispatch_tasks"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True
)
celery_app.conf.beat_schedule = {
    "check-expired-offers-every-5-seconds": {
        "task": "app.workers.dispatch_tasks.process_expired_offers",
        "schedule": 5.0,
    },
}