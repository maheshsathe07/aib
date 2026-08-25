from fastapi import APIRouter

router = APIRouter()

@router.get("/health/classify")
async def _health():
    return {"classify": "ok"}
