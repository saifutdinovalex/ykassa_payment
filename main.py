from fastapi import FastAPI
from app.api.endpoints import router
from app.database import engine, Base
import logging

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Landing Payment API")
app.include_router(router, prefix="/api", tags=["payments"])

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logging.info("Database tables created (if not exist)")

@app.on_event("shutdown")
async def shutdown():
    await engine.dispose()
