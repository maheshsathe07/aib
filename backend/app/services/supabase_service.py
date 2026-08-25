import asyncpg
from typing import List, Dict, Optional
from app.config import settings
import logging

logger = logging.getLogger(__name__)

class SupabaseService:
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None
        self.url = settings.SUPABASE_URL
        self.key = settings.SUPABASE_SERVICE_KEY
        self.jwt_secret = settings.SUPABASE_JWT_SECRET
    
    async def connect(self):
        """Initialize connection pool"""
        from urllib.parse import urlparse
        parsed = urlparse(self.url)
        host = parsed.hostname
        database = parsed.path.lstrip('/') or 'postgres'
        
        self.pool = await asyncpg.create_pool(
            host=host,
            port=5432,
            user="postgres",
            password=self.key,
            database=database,
            min_size=1,
            max_size=10,
            ssl='require'
        )
        logger.info("Connected to Supabase")
    
    async def disconnect(self):
        if self.pool:
            await self.pool.close()
            logger.info("Disconnected from Supabase")

    async def create_bookmark(self, user_id: str, url: str, title: str, domain: str, folder_id: Optional[str] = None, description: Optional[str] = None, tags: Optional[str] = None, confidence: float = 0.0) -> Dict:
        query = """
            INSERT INTO public.bookmarks 
            (user_id, url, title, domain, folder_id, description, tags, classification_confidence)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            RETURNING id, url, title, folder_id, created_at
        """
        async with self.pool.acquire() as conn:
            result = await conn.fetchrow(query, user_id, url, title, domain, folder_id, description, tags, confidence)
            return dict(result) if result else None

    async def get_bookmarks(self, user_id: str, folder_id: Optional[str] = None, skip: int = 0, limit: int = 20, search_query: Optional[str] = None) -> List[Dict]:
        params = [user_id]
        query = "SELECT * FROM public.bookmarks WHERE user_id = $1"
        if folder_id:
            params.append(folder_id)
            query += f" AND folder_id = ${len(params)}"
        if search_query:
            params.append(search_query)
            query += f" AND to_tsvector('english', title || ' ' || COALESCE(description, '')) @@ plainto_tsquery('english', ${len(params)})"
        params.extend([limit, skip])
        query += f" ORDER BY created_at DESC LIMIT ${len(params)-1} OFFSET ${len(params)}"
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
            return [dict(r) for r in rows]

# Global instance
supabase_service = SupabaseService()
