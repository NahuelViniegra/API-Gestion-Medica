from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from ..core.database import get_db
from ..services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.post(
    "/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED
)
async def register(user_data: schemas.UserRegister, db: DbSession):
    """Register a new user with email and password."""
    return await auth_service.register_user(db, user_data=user_data)


@router.post("/login", response_model=schemas.Token)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
):
    """Authenticate with email (as username) and password. Returns JWT."""
    return await auth_service.login_user(
        db, email=form_data.username, password=form_data.password
    )
