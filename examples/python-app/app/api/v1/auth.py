"""
Authentication endpoints for user login, registration, and token management
"""

from datetime import timedelta
from typing import Optional
from fastapi import APIRouter, HTTPException, status, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field

from app.core.config import settings
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    get_current_user,
    security,
    check_rate_limit
)

router = APIRouter()

# =============================================================================
# Request/Response Models
# =============================================================================

class UserRegistration(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters")
    name: str = Field(..., min_length=2, max_length=50)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    is_active: bool

class AuthResponse(BaseModel):
    message: str
    user: UserResponse
    token: TokenResponse
    request_id: str

class TokenRefresh(BaseModel):
    refresh_token: str

class PasswordResetRequest(BaseModel):
    email: EmailStr

class PasswordReset(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8)

# =============================================================================
# Authentication Endpoints
# =============================================================================

@router.post("/register", response_model=AuthResponse)
async def register_user(
    user_data: UserRegistration,
    request: Request,
    rate_limit_check: bool = Depends(check_rate_limit)
):
    """
    Register a new user account
    """
    if not settings.enable_user_registration:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User registration is disabled"
        )
    
    # In a real application, check if user already exists in database
    # For demo purposes, we'll simulate this check
    existing_user = None  # await get_user_by_email(user_data.email)
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists"
        )
    
    # Hash password
    hashed_password = get_password_hash(user_data.password)
    
    # Create user (in real app, save to database)
    user = {
        "id": f"user_{int(time.time() * 1000)}",
        "email": user_data.email,
        "name": user_data.name,
        "hashed_password": hashed_password,
        "role": "user",
        "is_active": True,
        "created_at": time.time()
    }
    
    # Create access token
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={
            "sub": user["id"],
            "email": user["email"],
            "role": user["role"],
            "is_active": user["is_active"]
        },
        expires_delta=access_token_expires
    )
    
    return AuthResponse(
        message="User registered successfully",
        user=UserResponse(
            id=user["id"],
            email=user["email"],
            name=user["name"],
            role=user["role"],
            is_active=user["is_active"]
        ),
        token=TokenResponse(
            access_token=access_token,
            expires_in=settings.access_token_expire_minutes * 60
        ),
        request_id=getattr(request.state, 'request_id', 'unknown')
    )

@router.post("/login", response_model=AuthResponse)
async def login_user(
    credentials: UserLogin,
    request: Request,
    rate_limit_check: bool = Depends(check_rate_limit)
):
    """
    Authenticate user and return access token
    """
    # In a real application, fetch user from database
    # For demo purposes, we'll simulate a user with demo credentials
    demo_user = {
        "id": "demo_user_123",
        "email": credentials.email,
        "name": "Demo User",
        "hashed_password": get_password_hash("Demo123!"),  # Demo password
        "role": "user",
        "is_active": True
    }
    
    # Verify user exists and password is correct
    if not demo_user or not verify_password(credentials.password, demo_user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    # Check if user is active
    if not demo_user["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is disabled"
        )
    
    # Create access token
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={
            "sub": demo_user["id"],
            "email": demo_user["email"],
            "role": demo_user["role"],
            "is_active": demo_user["is_active"]
        },
        expires_delta=access_token_expires
    )
    
    return AuthResponse(
        message="Login successful",
        user=UserResponse(
            id=demo_user["id"],
            email=demo_user["email"],
            name=demo_user["name"],
            role=demo_user["role"],
            is_active=demo_user["is_active"]
        ),
        token=TokenResponse(
            access_token=access_token,
            expires_in=settings.access_token_expire_minutes * 60
        ),
        request_id=getattr(request.state, 'request_id', 'unknown')
    )

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    request: Request = None
):
    """
    Refresh access token using existing valid token
    """
    try:
        # Verify current token and extract user data
        current_user = await get_current_user(credentials)
        
        # Create new access token
        access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
        access_token = create_access_token(
            data={
                "sub": current_user["id"],
                "email": current_user["email"],
                "role": current_user["role"],
                "is_active": current_user["is_active"]
            },
            expires_delta=access_token_expires
        )
        
        return TokenResponse(
            access_token=access_token,
            expires_in=settings.access_token_expire_minutes * 60
        )
        
    except HTTPException:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )

@router.post("/logout")
async def logout_user(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """
    Logout user (invalidate token)
    In a real application, you might want to:
    - Add token to a blacklist
    - Clear HTTP-only cookies
    - Invalidate refresh tokens
    """
    return {
        "message": "Successfully logged out",
        "request_id": getattr(request.state, 'request_id', 'unknown')
    }

@router.post("/forgot-password")
async def forgot_password(
    request_data: PasswordResetRequest,
    request: Request,
    rate_limit_check: bool = Depends(check_rate_limit)
):
    """
    Request password reset
    In a real application:
    - Check if user exists
    - Generate reset token
    - Send email with reset link
    - Store reset token with expiration
    """
    # For demo purposes, we'll just return a success message
    return {
        "message": "Password reset instructions sent to your email",
        "request_id": getattr(request.state, 'request_id', 'unknown')
    }

@router.post("/reset-password")
async def reset_password(
    reset_data: PasswordReset,
    request: Request,
    rate_limit_check: bool = Depends(check_rate_limit)
):
    """
    Reset password using reset token
    In a real application:
    - Verify reset token
    - Check token expiration
    - Update user password
    - Invalidate reset token
    """
    # For demo purposes, we'll just return a success message
    return {
        "message": "Password reset successfully",
        "request_id": getattr(request.state, 'request_id', 'unknown')
    }

@router.get("/verify-token")
async def verify_token_endpoint(
    current_user: dict = Depends(get_current_user),
    request: Request = None
):
    """
    Verify if the current token is valid and return user info
    """
    return {
        "valid": True,
        "user": UserResponse(
            id=current_user["id"],
            email=current_user["email"],
            name=current_user.get("name", "User"),
            role=current_user["role"],
            is_active=current_user["is_active"]
        ),
        "request_id": getattr(request.state, 'request_id', 'unknown')
    }

# =============================================================================
# Additional Imports
# =============================================================================

import time
