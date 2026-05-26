from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, schemas
from ..core.security import create_access_token, hash_password, verify_password
from ..core.transactions import commit_or_rollback
from ..repositories import users as users_repo


async def register_user(
    db: AsyncSession, user_data: schemas.UserRegister
) -> models.User:
    existing_user = await users_repo.get_user_by_email(db, email=user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El email ya se encuentra registrado",
        )

    db_user = models.User(
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        is_admin=False,
    )
    db.add(db_user)
    await commit_or_rollback(db)
    await db.refresh(db_user)
    return db_user


async def login_user(
    db: AsyncSession, email: str, password: str
) -> schemas.Token:
    user = await users_repo.get_user_by_email(db, email=email)
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email o contraseÃ±a incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": user.email, "is_admin": user.is_admin, "user_id": user.id}
    )
    return schemas.Token(access_token=access_token)
