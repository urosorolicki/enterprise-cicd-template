"""
Redis cache configuration and connection management
"""

import json
from typing import Any, Optional, Union
import redis.asyncio as redis
import structlog

from app.core.config import settings

logger = structlog.get_logger()

# =============================================================================
# Redis Client Configuration
# =============================================================================

class RedisClient:
    """Redis client manager with connection pooling"""
    
    def __init__(self):
        self.client: Optional[redis.Redis] = None
        self._connected = False
    
    async def connect(self):
        """Initialize Redis connection"""
        if self._connected:
            return
            
        if not settings.redis_url:
            logger.warning("No Redis URL configured, skipping Redis setup")
            return
        
        try:
            # Create Redis client with connection pool
            self.client = redis.from_url(
                settings.redis_url,
                password=settings.redis_password,
                db=settings.redis_db,
                encoding="utf-8",
                decode_responses=True,
                health_check_interval=30,
                socket_keepalive=True,
                socket_keepalive_options={}
            )
            
            # Test connection
            await self.client.ping()
            
            self._connected = True
            logger.info("Redis connected successfully")
            
        except Exception as e:
            logger.error("Failed to connect to Redis", error=str(e))
            raise
    
    async def disconnect(self):
        """Close Redis connection"""
        if not self._connected:
            return
            
        try:
            if self.client:
                await self.client.close()
            
            self._connected = False
            logger.info("Redis disconnected")
            
        except Exception as e:
            logger.error("Error disconnecting from Redis", error=str(e))
    
    async def ping(self) -> bool:
        """Test Redis connection"""
        if not self._connected:
            await self.connect()
        
        if not self.client:
            return False
        
        try:
            result = await self.client.ping()
            return result
        except Exception:
            return False
    
    async def set(
        self,
        key: str,
        value: Union[str, dict, list, int, float],
        expire: Optional[int] = None
    ) -> bool:
        """Set a key-value pair with optional expiration"""
        if not self._connected:
            await self.connect()
        
        if not self.client:
            return False
        
        try:
            # Serialize complex data types
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            elif not isinstance(value, str):
                value = str(value)
            
            result = await self.client.set(key, value, ex=expire)
            return bool(result)
            
        except Exception as e:
            logger.error("Redis SET error", key=key, error=str(e))
            return False
    
    async def get(self, key: str, default: Any = None) -> Any:
        """Get value by key"""
        if not self._connected:
            await self.connect()
        
        if not self.client:
            return default
        
        try:
            value = await self.client.get(key)
            
            if value is None:
                return default
            
            # Try to deserialize JSON
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
                
        except Exception as e:
            logger.error("Redis GET error", key=key, error=str(e))
            return default
    
    async def delete(self, *keys: str) -> int:
        """Delete one or more keys"""
        if not self._connected:
            await self.connect()
        
        if not self.client:
            return 0
        
        try:
            result = await self.client.delete(*keys)
            return result
            
        except Exception as e:
            logger.error("Redis DELETE error", keys=keys, error=str(e))
            return 0
    
    async def exists(self, *keys: str) -> int:
        """Check if keys exist"""
        if not self._connected:
            await self.connect()
        
        if not self.client:
            return 0
        
        try:
            result = await self.client.exists(*keys)
            return result
            
        except Exception as e:
            logger.error("Redis EXISTS error", keys=keys, error=str(e))
            return 0
    
    async def expire(self, key: str, seconds: int) -> bool:
        """Set expiration for a key"""
        if not self._connected:
            await self.connect()
        
        if not self.client:
            return False
        
        try:
            result = await self.client.expire(key, seconds)
            return bool(result)
            
        except Exception as e:
            logger.error("Redis EXPIRE error", key=key, error=str(e))
            return False
    
    async def ttl(self, key: str) -> int:
        """Get time to live for a key"""
        if not self._connected:
            await self.connect()
        
        if not self.client:
            return -1
        
        try:
            result = await self.client.ttl(key)
            return result
            
        except Exception as e:
            logger.error("Redis TTL error", key=key, error=str(e))
            return -1
    
    async def incr(self, key: str, amount: int = 1) -> int:
        """Increment a counter"""
        if not self._connected:
            await self.connect()
        
        if not self.client:
            return 0
        
        try:
            result = await self.client.incrby(key, amount)
            return result
            
        except Exception as e:
            logger.error("Redis INCR error", key=key, error=str(e))
            return 0
    
    async def decr(self, key: str, amount: int = 1) -> int:
        """Decrement a counter"""
        if not self._connected:
            await self.connect()
        
        if not self.client:
            return 0
        
        try:
            result = await self.client.decrby(key, amount)
            return result
            
        except Exception as e:
            logger.error("Redis DECR error", key=key, error=str(e))
            return 0
    
    async def hset(self, name: str, mapping: dict) -> int:
        """Set hash fields"""
        if not self._connected:
            await self.connect()
        
        if not self.client:
            return 0
        
        try:
            # Serialize values
            serialized_mapping = {}
            for key, value in mapping.items():
                if isinstance(value, (dict, list)):
                    serialized_mapping[key] = json.dumps(value)
                else:
                    serialized_mapping[key] = str(value)
            
            result = await self.client.hset(name, mapping=serialized_mapping)
            return result
            
        except Exception as e:
            logger.error("Redis HSET error", name=name, error=str(e))
            return 0
    
    async def hget(self, name: str, key: str, default: Any = None) -> Any:
        """Get hash field value"""
        if not self._connected:
            await self.connect()
        
        if not self.client:
            return default
        
        try:
            value = await self.client.hget(name, key)
            
            if value is None:
                return default
            
            # Try to deserialize JSON
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
                
        except Exception as e:
            logger.error("Redis HGET error", name=name, key=key, error=str(e))
            return default
    
    async def hgetall(self, name: str) -> dict:
        """Get all hash fields"""
        if not self._connected:
            await self.connect()
        
        if not self.client:
            return {}
        
        try:
            result = await self.client.hgetall(name)
            
            # Try to deserialize JSON values
            deserialized_result = {}
            for key, value in result.items():
                try:
                    deserialized_result[key] = json.loads(value)
                except (json.JSONDecodeError, TypeError):
                    deserialized_result[key] = value
            
            return deserialized_result
            
        except Exception as e:
            logger.error("Redis HGETALL error", name=name, error=str(e))
            return {}
    
    @property
    def is_connected(self) -> bool:
        """Check if Redis is connected"""
        return self._connected

# =============================================================================
# Redis Client Instance
# =============================================================================

redis_client = RedisClient()

# =============================================================================
# Health Check Function
# =============================================================================

async def check_redis_health() -> dict:
    """Check Redis health"""
    if not settings.redis_url:
        return {"status": "disabled", "message": "Redis not configured"}
    
    try:
        if await redis_client.ping():
            return {"status": "healthy", "message": "Redis connection OK"}
        else:
            return {"status": "unhealthy", "message": "Redis ping failed"}
            
    except Exception as e:
        return {"status": "unhealthy", "message": f"Redis error: {str(e)}"}

# =============================================================================
# Cache Decorators and Utilities
# =============================================================================

def cache_key(*args, **kwargs) -> str:
    """Generate cache key from arguments"""
    key_parts = []
    
    # Add positional arguments
    for arg in args:
        if isinstance(arg, (dict, list)):
            key_parts.append(json.dumps(arg, sort_keys=True))
        else:
            key_parts.append(str(arg))
    
    # Add keyword arguments
    for key, value in sorted(kwargs.items()):
        if isinstance(value, (dict, list)):
            key_parts.append(f"{key}:{json.dumps(value, sort_keys=True)}")
        else:
            key_parts.append(f"{key}:{value}")
    
    return ":".join(key_parts)

def cache_decorator(expire: int = 300, key_prefix: str = "cache"):
    """Cache decorator for functions"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Generate cache key
            key = f"{key_prefix}:{func.__name__}:{cache_key(*args, **kwargs)}"
            
            # Try to get from cache
            cached_result = await redis_client.get(key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = await func(*args, **kwargs)
            await redis_client.set(key, result, expire=expire)
            
            return result
        return wrapper
    return decorator
