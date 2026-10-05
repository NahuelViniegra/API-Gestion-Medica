import os

# Las pruebas no dependen de un .env local: se fija una clave solo para tests.
os.environ.setdefault("SECRET_KEY", "clave-solo-para-tests")

import pytest_asyncio  # noqa: E402
from httpx import AsyncClient, ASGITransport  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app import models  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402

# Create an in-memory SQLite database for testing
SQLALCHEMY_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

ADMIN_EMAIL = "admin@test.com"
PATIENT_EMAIL = "paciente@test.com"
PASSWORD = "password-de-prueba"

engine = create_async_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestingSessionLocal = async_sessionmaker(
    autocommit=False, autoflush=False, expire_on_commit=False, bind=engine, class_=AsyncSession
)

@pytest_asyncio.fixture(scope="function")
async def db_session():
    """Fixture to provide a clean database session for each test."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestingSessionLocal() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession):
    """Fixture to provide an async HTTP client with database dependency overridden."""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


async def _create_user(
    db_session: AsyncSession, email: str, is_admin: bool
) -> models.User:
    user = models.User(
        first_name="Admin" if is_admin else "Paciente",
        last_name="Prueba",
        email=email,
        hashed_password=hash_password(PASSWORD),
        is_admin=is_admin,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


async def _login_headers(client: AsyncClient, email: str) -> dict[str, str]:
    response = await client.post(
        "/auth/login", data={"username": email, "password": PASSWORD}
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest_asyncio.fixture(scope="function")
async def admin_user(db_session: AsyncSession) -> models.User:
    return await _create_user(db_session, ADMIN_EMAIL, is_admin=True)


@pytest_asyncio.fixture(scope="function")
async def patient_user(db_session: AsyncSession) -> models.User:
    return await _create_user(db_session, PATIENT_EMAIL, is_admin=False)


@pytest_asyncio.fixture(scope="function")
async def admin_headers(
    client: AsyncClient, admin_user: models.User
) -> dict[str, str]:
    """Authorization header of an authenticated administrator."""
    return await _login_headers(client, admin_user.email)


@pytest_asyncio.fixture(scope="function")
async def patient_headers(
    client: AsyncClient, patient_user: models.User
) -> dict[str, str]:
    """Authorization header of an authenticated patient (non-admin)."""
    return await _login_headers(client, patient_user.email)


@pytest_asyncio.fixture(scope="function")
async def admin_client(
    client: AsyncClient, admin_headers: dict[str, str]
) -> AsyncClient:
    """The shared client already authenticated as an administrator."""
    client.headers.update(admin_headers)
    return client
