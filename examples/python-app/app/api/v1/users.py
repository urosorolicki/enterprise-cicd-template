"""
User management endpoints for CRUD operations and profile management
"""

import time
from typing import List, Optional
from fastapi import APIRouter, HTTPException, status, Depends, Request, Query
from pydantic import BaseModel, EmailStr, Field

from app.core.security import (
    get_current_user,
    get_current_active_user,
    get_admin_user,
    can_access_resource,
    check_rate_limit
)

router = APIRouter()

# =============================================================================
# Request/Response Models
# =============================================================================

class UserUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=50)
    email: Optional[EmailStr] = None

class UserCreate(BaseModel):
    email: EmailStr
    name: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=8)
    role: str = Field(default="user", pattern="^(user|admin|moderator)$")

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    is_active: bool
    created_at: float
    last_login: Optional[float] = None

class UserListResponse(BaseModel):
    users: List[UserResponse]
    pagination: dict
    request_id: str

class RoleUpdate(BaseModel):
    role: str = Field(..., pattern="^(user|admin|moderator)$")

class UserStatusUpdate(BaseModel):
    is_active: bool

# =============================================================================
# Mock Data (In real app, this would come from database)
# =============================================================================

def get_mock_users():
    """Get mock users for demo purposes"""
    return [
        {
            "id": "user_1",
            "email": "user1@example.com",
            "name": "John Doe",
            "role": "user",
            "is_active": True,
            "created_at": time.time() - 86400,
            "last_login": time.time() - 3600
        },
        {
            "id": "user_2",
            "email": "user2@example.com",
            "name": "Jane Smith",
            "role": "moderator",
            "is_active": True,
            "created_at": time.time() - 172800,
            "last_login": time.time() - 1800
        },
        {
            "id": "user_3",
            "email": "admin@example.com",
            "name": "Admin User",
            "role": "admin",
            "is_active": True,
            "created_at": time.time() - 259200,
            "last_login": time.time() - 900
        }
    ]

def find_user_by_id(user_id: str) -> Optional[dict]:
    """Find user by ID (mock implementation)"""
    users = get_mock_users()
    return next((user for user in users if user["id"] == user_id), None)

# =============================================================================
# User Profile Endpoints
# =============================================================================

@router.get("/profile", response_model=UserResponse)
async def get_user_profile(
    request: Request,
    current_user: dict = Depends(get_current_active_user)
):
    """
    Get current user's profile
    """
    # In real app, fetch from database
    user_data = find_user_by_id(current_user["id"]) or {
        "id": current_user["id"],
        "email": current_user["email"],
        "name": current_user.get("name", "User"),
        "role": current_user["role"],
        "is_active": current_user["is_active"],
        "created_at": time.time() - 86400,
        "last_login": time.time()
    }
    
    return UserResponse(**user_data)

@router.put("/profile", response_model=UserResponse)
async def update_user_profile(
    user_update: UserUpdate,
    request: Request,
    current_user: dict = Depends(get_current_active_user),
    rate_limit_check: bool = Depends(check_rate_limit)
):
    """
    Update current user's profile
    """
    # Get current user data
    user_data = find_user_by_id(current_user["id"]) or {
        "id": current_user["id"],
        "email": current_user["email"],
        "name": current_user.get("name", "User"),
        "role": current_user["role"],
        "is_active": current_user["is_active"],
        "created_at": time.time() - 86400,
        "last_login": time.time()
    }
    
    # Update fields
    if user_update.name is not None:
        user_data["name"] = user_update.name
    
    if user_update.email is not None:
        # In real app, check if email is already taken
        user_data["email"] = user_update.email
    
    # In real app, save to database
    
    return UserResponse(**user_data)

# =============================================================================
# User Management Endpoints (Admin only)
# =============================================================================

@router.get("/", response_model=UserListResponse)
async def list_users(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search by name or email"),
    role: Optional[str] = Query(None, description="Filter by role"),
    current_user: dict = Depends(get_admin_user)
):
    """
    List all users (admin only)
    """
    # Get all users (in real app, query database with pagination)
    all_users = get_mock_users()
    
    # Apply filters
    if search:
        search_lower = search.lower()
        all_users = [
            user for user in all_users
            if search_lower in user["name"].lower() or search_lower in user["email"].lower()
        ]
    
    if role:
        all_users = [user for user in all_users if user["role"] == role]
    
    # Pagination
    total_users = len(all_users)
    start_index = (page - 1) * limit
    end_index = start_index + limit
    paginated_users = all_users[start_index:end_index]
    
    return UserListResponse(
        users=[UserResponse(**user) for user in paginated_users],
        pagination={
            "page": page,
            "limit": limit,
            "total": total_users,
            "pages": (total_users + limit - 1) // limit
        },
        request_id=getattr(request.state, 'request_id', 'unknown')
    )

@router.get("/{user_id}", response_model=UserResponse)
async def get_user_by_id(
    user_id: str,
    request: Request,
    current_user: dict = Depends(get_current_active_user)
):
    """
    Get user by ID (users can only access their own profile unless admin)
    """
    # Check permissions
    if not can_access_resource(current_user, user_id) and current_user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Find user
    user_data = find_user_by_id(user_id)
    if not user_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return UserResponse(**user_data)

@router.post("/", response_model=UserResponse)
async def create_user(
    user_data: UserCreate,
    request: Request,
    current_user: dict = Depends(get_admin_user),
    rate_limit_check: bool = Depends(check_rate_limit)
):
    """
    Create new user (admin only)
    """
    # Check if user already exists
    existing_users = get_mock_users()
    if any(user["email"] == user_data.email for user in existing_users):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists"
        )
    
    # Create user (in real app, save to database)
    new_user = {
        "id": f"user_{int(time.time() * 1000)}",
        "email": user_data.email,
        "name": user_data.name,
        "role": user_data.role,
        "is_active": True,
        "created_at": time.time(),
        "last_login": None
    }
    
    return UserResponse(**new_user)

@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_update: UserUpdate,
    request: Request,
    current_user: dict = Depends(get_current_active_user),
    rate_limit_check: bool = Depends(check_rate_limit)
):
    """
    Update user (users can update their own profile, admins can update any user)
    """
    # Check permissions
    if not can_access_resource(current_user, user_id) and current_user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Find user
    user_data = find_user_by_id(user_id)
    if not user_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update fields
    if user_update.name is not None:
        user_data["name"] = user_update.name
    
    if user_update.email is not None:
        # Check if email is already taken by another user
        existing_users = get_mock_users()
        if any(user["email"] == user_update.email and user["id"] != user_id for user in existing_users):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already taken"
            )
        user_data["email"] = user_update.email
    
    # In real app, save to database
    
    return UserResponse(**user_data)

@router.patch("/{user_id}/role", response_model=UserResponse)
async def update_user_role(
    user_id: str,
    role_update: RoleUpdate,
    request: Request,
    current_user: dict = Depends(get_admin_user),
    rate_limit_check: bool = Depends(check_rate_limit)
):
    """
    Update user role (admin only)
    """
    # Prevent admin from changing their own role
    if user_id == current_user["id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change your own role"
        )
    
    # Find user
    user_data = find_user_by_id(user_id)
    if not user_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update role
    user_data["role"] = role_update.role
    
    # In real app, save to database
    
    return UserResponse(**user_data)

@router.patch("/{user_id}/status", response_model=UserResponse)
async def update_user_status(
    user_id: str,
    status_update: UserStatusUpdate,
    request: Request,
    current_user: dict = Depends(get_admin_user),
    rate_limit_check: bool = Depends(check_rate_limit)
):
    """
    Update user active status (admin only)
    """
    # Prevent admin from deactivating their own account
    if user_id == current_user["id"] and not status_update.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account"
        )
    
    # Find user
    user_data = find_user_by_id(user_id)
    if not user_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update status
    user_data["is_active"] = status_update.is_active
    
    # In real app, save to database
    
    return UserResponse(**user_data)

@router.delete("/{user_id}")
async def delete_user(
    user_id: str,
    request: Request,
    current_user: dict = Depends(get_admin_user),
    rate_limit_check: bool = Depends(check_rate_limit)
):
    """
    Delete user (admin only)
    """
    # Prevent admin from deleting their own account
    if user_id == current_user["id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account"
        )
    
    # Find user
    user_data = find_user_by_id(user_id)
    if not user_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # In real app, delete from database and cleanup related data
    
    return {
        "message": "User deleted successfully",
        "request_id": getattr(request.state, 'request_id', 'unknown')
    }
