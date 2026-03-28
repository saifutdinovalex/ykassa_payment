from pydantic import BaseModel, Field, field_validator

class CreatePaymentRequest(BaseModel):
    unique_token: str = Field(..., max_length=255)
    amount: float = Field(..., gt=0, le=1_000_000)
    return_url: str = Field(..., max_length=500)

    @field_validator("unique_token")
    def validate_token(cls, v):
        if not v.isalnum() and not all(c in "-_" for c in v):
            raise ValueError("Invalid characters in token")
        return v

class PaymentResponse(BaseModel):
    payment_id: int
    confirmation_url: str
    yookassa_payment_id: str

class WebhookResponse(BaseModel):
    status: str = "ok"
