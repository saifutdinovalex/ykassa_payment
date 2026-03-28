import httpx
import base64
import hashlib
import hmac
import logging
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

def get_auth_header() -> str:
    credentials = f"{settings.YOOKASSA_SHOP_ID}:{settings.YOOKASSA_SECRET_KEY}"
    encoded = base64.b64encode(credentials.encode()).decode()
    return f"Basic {encoded}"

async def create_payment(
    amount: float,
    description: str,
    return_url: str,
    idempotence_key: str
) -> dict:
    url = f"{settings.YOOKASSA_API_URL}/payments"
    headers = {
        "Authorization": get_auth_header(),
        "Content-Type": "application/json",
        "Idempotence-Key": idempotence_key,
    }
    payload = {
        "amount": {"value": str(amount), "currency": "RUB"},
        "capture": True,
        "confirmation": {"type": "redirect", "return_url": return_url},
        "description": description,
    }
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload, headers=headers)
        response.raise_for_status()
        return response.json()

def verify_webhook_signature(request_body: bytes, signature_header: str) -> bool:
    if not settings.YOOKASSA_WEBHOOK_SECRET:
        logger.warning("Webhook secret not set, skipping signature verification")
        return True

    # Формируем подпись: HMAC-SHA256 от тела запроса
    expected_signature = hmac.new(
        settings.YOOKASSA_WEBHOOK_SECRET.encode(),
        request_body,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(expected_signature, signature_header)