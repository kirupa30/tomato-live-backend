import os
import hmac
import hashlib

body = b'{\n  "order_id": 18,\n  "amount": 100,\n  "status": "SUCCESS",\n  "provider_payment_id": "TEST-PAYMENT-018"\n}'

secret = os.getenv("PAYMENT_WEBHOOK_SECRET")

signature = hmac.new(
    secret.encode(),
    body,
    hashlib.sha256
).hexdigest()

print(signature)