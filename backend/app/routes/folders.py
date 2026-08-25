from fastapi import APIRouter

router = APIRouter()

@router.get("/health/folders")
async def _health():
    return {"folders": "ok"}
