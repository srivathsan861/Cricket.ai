from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
import uuid

from app.db.models import User
from app.schemas.auth import UserCreate, UserLogin, UserResponse, TokenResponse
from app.core.security import (
    get_password_hash, verify_password,
    create_access_token, create_refresh_token
)


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register_user(self, user_data: UserCreate) -> UserResponse:
        """Register new user"""
        # Check if user exists
        result = await self.db.execute(
            select(User).where(User.email == user_data.email)
        )
        existing_user = result.scalar_one_or_none()

        if existing_user:
            raise ValueError("Email already registered")

        # Validate role
        if user_data.role not in ['player', 'manager', 'admin']:
            raise ValueError("Invalid role")

        # Create user
        user = User(
            id=uuid.uuid4(),
            email=user_data.email,
            password_hash=get_password_hash(user_data.password),
            name=user_data.name,
            role=user_data.role,
            team=user_data.team,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)

        return UserResponse(
            id=str(user.id),
            email=user.email,
            name=user.name,
            role=user.role,
            team=user.team,
            created_at=user.created_at
        )

    async authenticate_user(self, email: str, password: str) -> UserResponse:
    """Authenticate user"""
    result = await self.db.execute(
        select(User).where(User.email == email)
    )
    user = result.scalar_one_or_none()

    if not user or not verify_password(password, user.password_hash):
        raise ValueError("Invalid credentials")

    if not user.is_active:
        raise ValueError("Account is disabled")

    return UserResponse(
        id=str(user.id),
        email=user.email,
        name=user.name,
        role=user.role,
        team=user.team,
        created_at=user.created_at
    )


async def create_tokens(self, user: UserResponse) -> TokenResponse:
    """Create JWT tokens for user"""
    user_data = {
        "sub": user.email,
        "role": user.role,
        "name": user.name
    }

    access_token = create_access_token(user_data)
    refresh_token = create_refresh_token(user_data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=user
    )