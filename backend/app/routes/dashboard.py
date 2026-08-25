from fastapi import APIRouter

router = APIRouter()

@router.get("/health/dashboard")
async def _health():
    return {"dashboard": "ok"}
