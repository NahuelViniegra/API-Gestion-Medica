from typing import Annotated, List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from ..database import get_db
from ..services import appointments as appointments_service

router = APIRouter(prefix="/appointments", tags=["Appointments"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=List[schemas.AppointmentResponse])
async def read_appointments(db: DbSession, skip: int = 0, limit: int = 100):
    return await appointments_service.get_appointments(db, skip=skip, limit=limit)


@router.post(
    "/", response_model=schemas.AppointmentResponse, status_code=status.HTTP_201_CREATED
)
async def create_appointment(appointment: schemas.AppointmentCreate, db: DbSession):
    return await appointments_service.create_appointment(
        db, appointment_data=appointment
    )


@router.delete("/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_appointment(appointment_id: int, db: DbSession):
    await appointments_service.delete_appointment(db, appointment_id=appointment_id)
