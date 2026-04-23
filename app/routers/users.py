from typing import Annotated, List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from ..core.database import get_db
from ..core.security import CurrentUserDep, AdminUserDep
from ..services import users as users_service

router = APIRouter(prefix="/users", tags=["Users"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=List[schemas.UserResponse])
async def read_users(
    current_user: AdminUserDep, db: DbSession, skip: int = 0, limit: int = 100
):
    """List all users. Admin only."""
    return await users_service.get_users(db, skip=skip, limit=limit)


@router.post(
    "/", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED
)
async def create_user(
    user: schemas.UserCreate, db: DbSession, current_user: AdminUserDep
):
    """Create a user (admin-managed, no password). Admin only."""
    return await users_service.create_user(db, user_data=user)


@router.get("/me", response_model=schemas.UserResponse)
async def read_current_user(current_user: CurrentUserDep):
    """Get the current authenticated user's profile."""
    return current_user


@router.get("/{user_id}", response_model=schemas.UserResponse)
async def read_user(user_id: int, db: DbSession, current_user: AdminUserDep):
    """Get a user by ID. Admin only."""
    return await users_service.get_user_by_id(db, user_id=user_id)


@router.patch("/{user_id}", response_model=schemas.UserResponse)
async def update_user(
    user_id: int, user: schemas.UserUpdate, db: DbSession, current_user: AdminUserDep
):
    """Update a user. Admin only."""
    return await users_service.update_user(db, user_id=user_id, update_data=user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: int, db: DbSession, current_user: AdminUserDep):
    """Delete a user. Admin only."""
    await users_service.delete_user(db, user_id=user_id)
