from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any

from app.db.database import get_db
from app.schemas.auth import UserCreate, UserLogin, TokenResponse
from app.services.auth_service import AuthService
from app.core.dependencies import rate_limit

router = APIRouter()


@router.post("/register", response_model=TokenResponse)
async def register(
        user_data: UserCreate,
        db: AsyncSession = Depends(get_db)
):
    """Register new user"""
    try:
        auth_service = AuthService(db)

        # Register user
        user = await auth_service.register_user(user_data)

        # Create tokens
        tokens = await auth_service.create_tokens(user)

        return tokens

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )


@router.post("/login", response_model=TokenResponse)
async def login(
        credentials: UserLogin,
        db: AsyncSession = Depends(get_db)
):
    """User login"""
    try:
        auth_service = AuthService(db)

        # Authenticate user
        user = await auth_service.authenticate_user(
            credentials.email, credentials.password
        )

        # Create tokens
        tokens = await auth_service.create_tokens(user)

        return tokens

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )


@router.post("/refresh")
async def refresh_token(refresh_token: str):
    """Refresh access token"""
    # Implementation for token refresh
    pass


@router.post("/logout")
async def logout(token: str = Depends(security)):
    """User logout (blacklist token)"""
    # Implementation for token blacklisting
    pass