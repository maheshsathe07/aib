from fastapi import APIRouter

router = APIRouter()

@router.get("/health/export")
async def _health():
    return {"export": "ok"}
