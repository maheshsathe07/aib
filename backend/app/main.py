from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.services.supabase_service import supabase_service
from app.middleware.auth_middleware import AuthMiddleware
from app.routes import bookmarks, folders, classify, dashboard, export
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="AI-organized Knowledge Base API"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(AuthMiddleware)

@app.on_event("startup")
async def startup():
    logger.info("Connecting to Supabase...")
    await supabase_service.connect()

@app.on_event("shutdown")
async def shutdown():
    logger.info("Disconnecting from Supabase...")
    await supabase_service.disconnect()

@app.get("/health")
async def health():
    return {"status": "ok", "service": "aib-backend"}

app.include_router(bookmarks.router, prefix=settings.API_V1_STR, tags=["bookmarks"])
app.include_router(folders.router, prefix=settings.API_V1_STR, tags=["folders"])
app.include_router(classify.router, prefix=settings.API_V1_STR, tags=["classify"])
app.include_router(dashboard.router, prefix=settings.API_V1_STR, tags=["dashboard"])
app.include_router(export.router, prefix=settings.API_V1_STR, tags=["export"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
