from typing import Optional, List
from fastapi import Header, HTTPException, status
from app.core.config import settings

async def verify_api_key(x_api_key: Optional[str] = Header(None)):
    """Verify API key for external access"""
    if not x_api_key or x_api_key != settings.API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    return True

async def get_pagination_params(
    skip: int = 0,
    limit: int = 100,
    max_limit: int = 1000
):
    """Get pagination parameters"""
    if limit > max_limit:
        limit = max_limit
    return {"skip": skip, "limit": limit}

async def get_sort_params(
    sort_by: str = "created_at",
    sort_order: str = "desc"
):
    """Get sorting parameters"""
    valid_orders = ["asc", "desc"]
    if sort_order not in valid_orders:
        sort_order = "desc"
    return {"sort_by": sort_by, "sort_order": sort_order}

async def validate_content_type(content_type: Optional[str] = Header("application/json")):
    """Validate content type"""
    if content_type != "application/json":
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only JSON content type is supported"
        )
    return content_type