from typing import Any, Optional, Union
import json
from datetime import timedelta
import redis.asyncio as redis
from functools import wraps
import pickle
import hashlib

from app.core.config import settings

class RedisCache:
    """Redis cache manager"""
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
    
    async def get(self, key: str) -> Optional[Any]:
        """Get cached value"""
        try:
            value = await self.redis.get(key)
            if value:
                return pickle.loads(value.encode('latin1') if isinstance(value, str) else value)
        except Exception as e:
            print(f"Cache get error: {e}")
        return None
    
    async def set(
        self, 
        key: str, 
        value: Any, 
        expire: Optional[int] = None
    ):
        """Set cached value with expiry"""
        try:
            serialized = pickle.dumps(value)
            if expire:
                await self.redis.setex(key, expire, serialized)
            else:
                await self.redis.set(key, serialized)
        except Exception as e:
            print(f"Cache set error: {e}")
    
    async def delete(self, key: str):
        """Delete cached value"""
        await self.redis.delete(key)
    
    async def clear_pattern(self, pattern: str):
        """Clear all keys matching pattern"""
        keys = await self.redis.keys(pattern)
        if keys:
            await self.redis.delete(*keys)
    
    async def exists(self, key: str) -> bool:
        """Check if key exists"""
        return await self.redis.exists(key) > 0
    
    async def incr(self, key: str) -> int:
        """Increment counter"""
        return await self.redis.incr(key)
    
    async def decr(self, key: str) -> int:
        """Decrement counter"""
        return await self.redis.decr(key)

def cache_key(func_name: str, *args, **kwargs) -> str:
    """Generate cache key from function arguments"""
    key_parts = [func_name]
    
    # Add args
    for arg in args:
        key_parts.append(str(arg))
    
    # Add kwargs
    for k, v in sorted(kwargs.items()):
        key_parts.append(f"{k}:{v}")
    
    key_string = ":".join(key_parts)
    return hashlib.md5(key_string.encode()).hexdigest()

def cache_result(expire: int = 3600):
    """Decorator for caching function results"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Skip cache for certain conditions
            if kwargs.get('nocache'):
                return await func(*args, **kwargs)
            
            # Generate cache key
            key = f"cache:{func.__module__}:{func.__name__}:{cache_key(func.__name__, *args, **kwargs)}"
            
            # Try to get from cache
            cache = RedisCache(await get_redis())
            cached = await cache.get(key)
            
            if cached is not None:
                return cached
            
            # Execute function
            result = await func(*args, **kwargs)
            
            # Cache result
            await cache.set(key, result, expire)
            
            return result
        return wrapper
    return decorator

# Singleton cache instance
_cache_instance: Optional[RedisCache] = None

async def get_cache() -> RedisCache:
    """Get cache instance"""
    global _cache_instance
    if _cache_instance is None:
        redis_client = redis.from_url(settings.REDIS_URL)
        _cache_instance = RedisCache(redis_client)
    return _cache_instance