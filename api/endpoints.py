from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services import payment_service
from app.schemas import CreatePaymentRequest, PaymentResponse, WebhookResponse
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/create-payment", response_model=PaymentResponse)
async def create_payment_endpoint(
    request_data: CreatePaymentRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await payment_service.initiate_payment(
            db=db,
            unique_token=request_data.unique_token,
            amount=request_data.amount,
            return_url=request_data.return_url,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Payment creation failed")
        raise HTTPException(status_code=500, detail="Payment creation failed")

@router.post("/webhook/yookassa", status_code=200, response_model=WebhookResponse)
async def yookassa_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    body = await request.body()
    signature_header = request.headers.get("X-Yookassa-Signature", "")
    await payment_service.handle_webhook(db, body, signature_header)
    return {"status": "ok"}