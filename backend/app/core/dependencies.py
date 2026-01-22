from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from typing import AsyncGenerator
import redis.asyncio as redis

from app.db.database import get_db, AsyncSessionLocal
from app.core.config import settings
from app.core.security import get_current_user

security = HTTPBearer()

async def get_redis() -> redis.Redis:
    """Get Redis connection"""
    return redis.Redis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True
    )

async def get_current_active_user(
    token: str = Depends(security)
) -> dict:
    """Get current active user"""
    return await get_current_user(token)

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

def require_role(role: str):
    """Role requirement dependency"""
    async def role_checker(current_user: dict = Depends(get_current_active_user)):
        if current_user.get("role") != role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {role} role"
            )
        return current_user
    return role_checker

# Role-specific dependencies
get_current_player = require_role("player")
get_current_manager = require_role("manager")
get_current_admin = require_role("admin")

async def rate_limit(request, redis_client: redis.Redis, limit: int = 60):
    """Rate limiting dependency"""
    ip = request.client.host
    key = f"rate_limit:{ip}"
    
    current = await redis_client.incr(key)
    if current == 1:
        await redis_client.expire(key, 60)
    
    if current > limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded"
        )