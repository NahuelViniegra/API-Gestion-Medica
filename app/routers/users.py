from typing import Annotated, List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from ..database import get_db
from ..services import users as users_service

router = APIRouter(prefix="/users", tags=["Users"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=List[schemas.UserResponse])
async def read_users(db: DbSession, skip: int = 0, limit: int = 100):
    return await users_service.get_users(db, skip=skip, limit=limit)


@router.post(
    "/", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED
)
async def create_user(user: schemas.UserCreate, db: DbSession):
    return await users_service.create_user(db, user_data=user)


@router.get("/{user_id}", response_model=schemas.UserResponse)
async def read_user(user_id: int, db: DbSession):
    return await users_service.get_user_by_id(db, user_id=user_id)


@router.patch("/{user_id}", response_model=schemas.UserResponse)
async def update_user(user_id: int, user: schemas.UserUpdate, db: DbSession):
    return await users_service.update_user(db, user_id=user_id, update_data=user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: int, db: DbSession):
    await users_service.delete_user(db, user_id=user_id)
