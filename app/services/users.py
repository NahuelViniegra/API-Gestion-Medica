import secrets

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from .. import schemas
from ..core.security import hash_password
from ..core.transactions import commit_or_rollback
from ..repositories import users as users_repo


async def get_users(db: AsyncSession, skip: int = 0, limit: int = 100):
    return await users_repo.get_users(db, skip=skip, limit=limit)


async def get_user_by_id(db: AsyncSession, user_id: int):
    user = await users_repo.get_user_by_id(db, user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Paciente no encontrado")
    return user


async def create_user(db: AsyncSession, user_data: schemas.UserCreate):
    existing_user = await users_repo.get_user_by_email(db, email=user_data.email)
    if existing_user:
        raise HTTPException(status_code=400, detail="El email ya se encuentra registrado")
    # Alta administrada: el usuario no tiene contraseña propia, por lo que se guarda
    # un hash de un valor aleatorio que nadie conoce y no puede iniciar sesión.
    unusable_password = hash_password(secrets.token_urlsafe(32))
    db_user = await users_repo.create_user(
        db, user_data=user_data, hashed_password=unusable_password
    )
    await commit_or_rollback(db)
    return db_user


async def update_user(db: AsyncSession, user_id: int, update_data: schemas.UserUpdate):
    db_user = await users_repo.get_user_by_id(db, user_id=user_id)
    if not db_user:
        raise HTTPException(status_code=404, detail="Paciente no encontrado")

    # If email is being changed, verify new email is not taken
    if update_data.email and update_data.email != db_user.email:
        existing = await users_repo.get_user_by_email(db, email=update_data.email)
        if existing:
            raise HTTPException(status_code=400, detail="El email ya se encuentra registrado")

    updated_user = await users_repo.update_user(
        db, db_user=db_user, update_data=update_data
    )
    await commit_or_rollback(db)
    return updated_user


async def delete_user(db: AsyncSession, user_id: int):
    db_user = await users_repo.get_user_by_id(db, user_id=user_id)
    if not db_user:
        raise HTTPException(status_code=404, detail="Paciente no encontrado")
    await users_repo.delete_user(db, db_user=db_user)
    await commit_or_rollback(db)
