import pytest
from fastapi import HTTPException
from jose import jwt

from app import models, schemas
from app.core.config import settings
from app.core.security import hash_password
from app.services import auth as auth_service


@pytest.mark.asyncio
async def test_register_user_success(db_session):
    user = await auth_service.register_user(
        db_session,
        schemas.UserRegister(
            first_name="Ana",
            last_name="Perez",
            email="ana@example.com",
            password="secret123",
        ),
    )

    assert user.id is not None
    assert user.email == "ana@example.com"
    assert user.is_admin is False
    assert user.hashed_password != "secret123"


@pytest.mark.asyncio
async def test_register_user_duplicate_email(db_session):
    db_session.add(
        models.User(
            first_name="Ana",
            last_name="Perez",
            email="ana@example.com",
            hashed_password=hash_password("secret123"),
            is_admin=False,
        )
    )
    await db_session.commit()

    with pytest.raises(HTTPException) as exc_info:
        await auth_service.register_user(
            db_session,
            schemas.UserRegister(
                first_name="Otra",
                last_name="Persona",
                email="ana@example.com",
                password="secret123",
            ),
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "El email ya se encuentra registrado"


@pytest.mark.asyncio
async def test_login_user_success_returns_token_with_expected_claims(db_session):
    user = models.User(
        first_name="Ana",
        last_name="Perez",
        email="ana@example.com",
        hashed_password=hash_password("secret123"),
        is_admin=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = await auth_service.login_user(
        db_session, email="ana@example.com", password="secret123"
    )
    payload = jwt.decode(
        token.access_token, settings.secret_key, algorithms=[settings.algorithm]
    )

    assert token.token_type == "bearer"
    assert payload["sub"] == "ana@example.com"
    assert payload["is_admin"] is True
    assert payload["user_id"] == user.id
    assert "exp" in payload


@pytest.mark.asyncio
async def test_login_user_with_unknown_email_raises_401(db_session):
    with pytest.raises(HTTPException) as exc_info:
        await auth_service.login_user(
            db_session, email="missing@example.com", password="secret123"
        )

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Email o contraseÃ±a incorrectos"


@pytest.mark.asyncio
async def test_login_user_with_wrong_password_raises_401(db_session):
    db_session.add(
        models.User(
            first_name="Ana",
            last_name="Perez",
            email="ana@example.com",
            hashed_password=hash_password("secret123"),
            is_admin=False,
        )
    )
    await db_session.commit()

    with pytest.raises(HTTPException) as exc_info:
        await auth_service.login_user(
            db_session, email="ana@example.com", password="wrongpass"
        )

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Email o contraseÃ±a incorrectos"
