# TOMATO-LIVE – Real-Time Food Delivery Backend

## Project Overview
TOMATO-LIVE is a FastAPI-based food delivery backend designed to manage orders, payments, rider dispatch, and real-time delivery tracking.

## Technology Stack
- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Redis
- Celery
- JWT Authentication
- WebSockets

## Features
- Customer, restaurant, rider, and admin authentication.
- Order creation with idempotency support.
- Order status management.
- Rider location updates.
- Background rider dispatch using Celery.
- Rider offer acceptance and expiry handling.
- Real-time order tracking using WebSockets.
- HMAC-SHA256 payment webhook verification.
- Customer support API using order database information.
- Swagger API documentation.

## Installation

1. Clone the repository.
2. Create and activate a virtual environment.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Configure the environment variables in a local `.env` file.
5. Start PostgreSQL and Redis.

## Run the API

```bash
uvicorn app.main:app --reload
```

Open API documentation:

http://127.0.0.1:8000/docs

## Background Services

Start the Celery worker:

```bash
celery -A app.workers.celery_app.celery_app worker --loglevel=info --pool=solo
```

Start Celery Beat:

```bash
celery -A app.workers.celery_app.celery_app beat --loglevel=info
```

## Run Tests

```bash
python -m pytest -v
```

## Security
- Store secrets in environment variables.
- Never commit `.env` or API credentials.
- Use a strong production JWT secret.
- Enable evaluation endpoints only when required by the evaluator.

## Project Status
Core backend features are implemented. Integration, concurrency, load testing, and production deployment require further verification.