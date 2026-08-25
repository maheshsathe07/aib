from jose import JWTError, jwt
from app.config import settings
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class AuthService:
    def __init__(self):
        self.jwt_secret = settings.SUPABASE_JWT_SECRET
        self.algorithm = settings.JWT_ALGORITHM
    
    def verify_token(self, token: str) -> Optional[str]:
        try:
            payload = jwt.decode(token, self.jwt_secret, algorithms=[self.algorithm])
            user_id: str = payload.get("sub")
            if user_id is None:
                logger.warning("Token missing 'sub' claim")
                return None
            return user_id
        except JWTError as e:
            logger.warning(f"Invalid token: {e}")
            return None
    
    def extract_token(self, auth_header: str) -> Optional[str]:
        if not auth_header:
            return None
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return None
        return parts[1]

auth_service = AuthService()
