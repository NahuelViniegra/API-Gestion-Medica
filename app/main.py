from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .routers import auth, users, specialties, doctors, appointments
from .core.database import engine, Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup to simplify testing natively (no alembic required here)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Could clean up connection here
    pass


app = FastAPI(
    title="Medical Management API",
    description="REST API para la gestión de médicos, especialidades y turnos.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(specialties.router)
app.include_router(doctors.router)
app.include_router(appointments.router)

app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
