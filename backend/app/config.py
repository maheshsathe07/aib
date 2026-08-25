from pydantic_settings import BaseSettings
from typing import Optional, List

class Settings(BaseSettings):
    # API
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "AIB - Knowledge Base"
    
    # Supabase
    SUPABASE_URL: str
    SUPABASE_ANON_KEY: str
    SUPABASE_SERVICE_KEY: str
    SUPABASE_JWT_SECRET: str
    
    # Groq
    GROQ_API_KEY: str
    GROQ_MODEL: str = "mixtral-8x7b-32768"
    GROQ_URL: str = "https://api.groq.ai/v1"
    LLM_CONFIDENCE_THRESHOLD: float = 0.6
    
    # Cache
    CACHE_TTL: int = 300  # 5 minutes
    
    # LLM
    BATCH_SIZE: int = 5
    LLM_TIMEOUT: int = 30
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # JWT
    JWT_ALGORITHM: str = "HS256"
    
    class Config:
        env_file = ".env"

settings = Settings()
