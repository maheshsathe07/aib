from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel, HttpUrl
from typing import Optional, List
from app.services.supabase_service import supabase_service
from app.services import classification_service
from app.services import rule_engine

router = APIRouter()


class BookmarkCreate(BaseModel):
    url: HttpUrl
    title: str
    description: Optional[str] = None
    folder_id: Optional[str] = None


class BookmarkOut(BaseModel):
    id: str
    url: HttpUrl
    title: str
    folder_id: Optional[str]
    created_at: str


@router.post("/bookmarks", response_model=BookmarkOut)
async def create_bookmark(payload: BookmarkCreate, request: Request):
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Classify the bookmark and apply rule-engine to derive tags/confidence
    cls = await classification_service.classify(str(payload.url), payload.title, payload.description)
    tags = rule_engine.apply_rules({'url': str(payload.url), 'title': payload.title, 'description': payload.description, 'classification': cls})
    tags_csv = ",".join(tags) if tags else None

    created = await supabase_service.create_bookmark(
        user_id=user_id,
        url=str(payload.url),
        title=payload.title,
        domain=payload.url.host if hasattr(payload.url, 'host') else payload.url.split('/')[2],
        folder_id=payload.folder_id,
        description=payload.description,
        tags=tags_csv,
        confidence=cls.get('confidence', 0.0)
    )

    if not created:
        raise HTTPException(status_code=500, detail="Failed to create bookmark")

    return created


@router.get("/bookmarks", response_model=List[BookmarkOut])
async def list_bookmarks(request: Request, folder_id: Optional[str] = None, skip: int = 0, limit: int = 20, q: Optional[str] = None):
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")

    rows = await supabase_service.get_bookmarks(user_id=user_id, folder_id=folder_id, skip=skip, limit=limit, search_query=q)
    return rows
