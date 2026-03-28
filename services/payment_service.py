import uuid
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import Payment, PaymentStatus
from app.services.yookassa import create_payment, verify_webhook_signature

logger = logging.getLogger(__name__)

async def get_or_create_payment(
    db: AsyncSession,
    unique_token: str,
    amount: float
) -> Payment:
    """Находит платёж по токену или создаёт новый."""
    result = await db.execute(
        select(Payment).where(Payment.unique_token == unique_token)
    )
    payment = result.scalar_one_or_none()

    if not payment:
        payment = Payment(
            unique_token=unique_token,
            amount=amount,
            status=PaymentStatus.PENDING,
        )
        db.add(payment)
        await db.commit()
        await db.refresh(payment)

    return payment

async def initiate_payment(
    db: AsyncSession,
    unique_token: str,
    amount: float,
    return_url: str
) -> dict:
    """Инициирует платёж в ЮKassa."""
    payment = await get_or_create_payment(db, unique_token, amount)

    if payment.status != PaymentStatus.PENDING:
        raise ValueError("Payment already processed")

    idempotence_key = str(uuid.uuid4())
    payment.idempotence_key = idempotence_key
    await db.commit()

    try:
        yookassa_response = await create_payment(
            amount=amount,
            description=f"Оплата счёта {unique_token}",
            return_url=return_url,
            idempotence_key=idempotence_key,
        )
    except Exception as e:
        logger.error(f"YooKassa API error: {e}")
        raise

    payment.yookassa_payment_id = yookassa_response["id"]
    await db.commit()

    return {
        "payment_id": payment.id,
        "confirmation_url": yookassa_response["confirmation"]["confirmation_url"],
        "yookassa_payment_id": yookassa_response["id"],
    }

async def handle_webhook(
    db: AsyncSession,
    body: bytes,
    signature_header: str
) -> None:
    """Обрабатывает уведомление от ЮKassa."""
    # Проверка подписи (если секрет задан)
    if not verify_webhook_signature(body, signature_header):
        logger.warning("Invalid webhook signature")
        return  # или raise HTTPException, но для вебхука лучше 200, чтобы не блокировать

    import json
    notification = json.loads(body)
    event = notification.get("event")
    if event not in ("payment.succeeded", "payment.canceled"):
        logger.info(f"Ignored event {event}")
        return

    payment_data = notification.get("object", {})
    yookassa_payment_id = payment_data.get("id")
    if not yookassa_payment_id:
        logger.warning("No payment id in webhook")
        return

    # Находим платёж по yookassa_payment_id
    result = await db.execute(
        select(Payment).where(Payment.yookassa_payment_id == yookassa_payment_id)
    )
    payment = result.scalar_one_or_none()
    if not payment:
        logger.warning(f"Payment not found for yookassa_id {yookassa_payment_id}")
        return

    # Идемпотентность: если статус уже успешный/отменён, не меняем
    if payment.status != PaymentStatus.PENDING:
        logger.info(f"Payment {payment.id} already {payment.status.value}, skipping")
        return

    if event == "payment.succeeded":
        payment.status = PaymentStatus.SUCCEEDED
    elif event == "payment.canceled":
        payment.status = PaymentStatus.CANCELED

    await db.commit()
    logger.info(f"Payment {payment.id} status updated to {payment.status.value}")