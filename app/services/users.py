from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from .. import schemas
from ..repositories import users as users_repo


async def get_users(db: AsyncSession, skip: int = 0, limit: int = 100):
    return await users_repo.get_users(db, skip=skip, limit=limit)


async def get_user_by_id(db: AsyncSession, user_id: int):
    user = await users_repo.get_user_by_id(db, user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


async def create_user(db: AsyncSession, user_data: schemas.UserCreate):
    existing_user = await users_repo.get_user_by_email(db, email=user_data.email)
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    return await users_repo.create_user(db, user_data=user_data)
