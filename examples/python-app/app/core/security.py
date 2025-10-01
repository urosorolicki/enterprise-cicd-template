"""
Security utilities for authentication and authorization
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from passlib.context import CryptContext
from jose import JWTError, jwt
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import settings

# =============================================================================
# Password Hashing
# =============================================================================

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)

# =============================================================================
# JWT Token Management
# =============================================================================

security = HTTPBearer()

def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    
    return encoded_jwt

def verify_token(token: str) -> Dict[str, Any]:
    """Verify and decode JWT token"""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

# =============================================================================
# Authentication Dependencies
# =============================================================================

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    """Get current authenticated user from JWT token"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = verify_token(credentials.credentials)
        user_id: str = payload.get("sub")
        
        if user_id is None:
            raise credentials_exception
            
        # In a real application, you would fetch user data from database
        # For demo purposes, we'll return the payload data
        return {
            "id": user_id,
            "email": payload.get("email"),
            "role": payload.get("role", "user"),
            "is_active": payload.get("is_active", True)
        }
        
    except JWTError:
        raise credentials_exception

async def get_current_active_user(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """Get current active user"""
    if not current_user.get("is_active", True):
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

async def get_admin_user(current_user: Dict[str, Any] = Depends(get_current_active_user)) -> Dict[str, Any]:
    """Get current user if they have admin role"""
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user

# =============================================================================
# Optional Authentication (for public endpoints that can benefit from user context)
# =============================================================================

async def get_optional_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> Optional[Dict[str, Any]]:
    """Get current user if token is provided, otherwise return None"""
    if not credentials:
        return None
    
    try:
        return await get_current_user(credentials)
    except HTTPException:
        return None

# =============================================================================
# API Key Authentication (for service-to-service communication)
# =============================================================================

class APIKeyAuth:
    """API Key authentication scheme"""
    
    def __init__(self, api_key_header: str = "X-API-Key"):
        self.api_key_header = api_key_header
    
    def __call__(self, request) -> bool:
        api_key = request.headers.get(self.api_key_header)
        
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="API key required"
            )
        
        # In a real application, validate the API key against a database
        # For demo purposes, we'll check against an environment variable
        valid_api_keys = getattr(settings, 'api_keys', [])
        
        if api_key not in valid_api_keys:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid API key"
            )
        
        return True

# =============================================================================
# Rate Limiting (simplified implementation)
# =============================================================================

class RateLimiter:
    """Simple rate limiter using Redis"""
    
    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
    
    async def check_rate_limit(self, identifier: str) -> bool:
        """Check if request is within rate limit"""
        from app.core.cache import redis_client
        
        if not redis_client.is_connected:
            return True  # Allow request if Redis is not available
        
        current_minute = int(datetime.utcnow().timestamp() // 60)
        key = f"rate_limit:{identifier}:{current_minute}"
        
        current_count = await redis_client.get(key, 0)
        
        if isinstance(current_count, str):
            current_count = int(current_count)
        
        if current_count >= self.requests_per_minute:
            return False
        
        # Increment counter with 60-second expiration
        await redis_client.incr(key)
        await redis_client.expire(key, 60)
        
        return True

# Default rate limiter
rate_limiter = RateLimiter()

async def check_rate_limit(request) -> bool:
    """Rate limiting dependency"""
    if not settings.enable_rate_limiting:
        return True
    
    # Use IP address as identifier (in production, consider using user ID for authenticated requests)
    identifier = request.client.host if request.client else "unknown"
    
    if not await rate_limiter.check_rate_limit(identifier):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded"
        )
    
    return True

# =============================================================================
# Permission Helpers
# =============================================================================

def require_permissions(*permissions: str):
    """Decorator to require specific permissions"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Extract user from kwargs (assumes it's passed as current_user)
            current_user = kwargs.get('current_user')
            
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required"
                )
            
            user_permissions = current_user.get("permissions", [])
            user_role = current_user.get("role", "user")
            
            # Admin has all permissions
            if user_role == "admin":
                return await func(*args, **kwargs)
            
            # Check if user has required permissions
            for permission in permissions:
                if permission not in user_permissions:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Permission required: {permission}"
                    )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator

def can_access_resource(user: Dict[str, Any], resource_owner_id: str) -> bool:
    """Check if user can access a resource"""
    # Admin can access everything
    if user.get("role") == "admin":
        return True
    
    # User can access their own resources
    if user.get("id") == resource_owner_id:
        return True
    
    return False
