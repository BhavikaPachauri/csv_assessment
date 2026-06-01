from fastapi import APIRouter
from sqlalchemy import text

from app.db.session import AsyncSessionLocal
from app.engines.ocr.tesseract import TesseractOCRBackend

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@router.get("/health/detailed")
async def health_detailed() -> dict:
    checks: dict = {}

    # DB
    try:
        async with AsyncSessionLocal() as db:
            await db.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as exc:
        checks["database"] = f"error: {exc}"

    # OCR
    ocr = TesseractOCRBackend()
    checks["tesseract"] = "available" if ocr.is_available() else "not installed"

    overall = "ok" if all(v in {"ok", "available"} for v in checks.values()) else "degraded"
    return {"status": overall, "checks": checks}
