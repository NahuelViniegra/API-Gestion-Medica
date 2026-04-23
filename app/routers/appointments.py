from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from app.core.database import get_db
from app.core.security import CurrentUserDep, AdminUserDep
from ..services import appointments as appointments_service

router = APIRouter(prefix="/appointments", tags=["Appointments"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=List[schemas.AppointmentResponse])
async def read_appointments(
    current_user: CurrentUserDep, db: DbSession, skip: int = 0, limit: int = 100
):
    """
    List appointments.
    - Admin: sees all appointments.
    - Patient: sees only their own appointments.
    """
    if current_user.is_admin:
        return await appointments_service.get_appointments(db, skip=skip, limit=limit)
    return await appointments_service.get_appointments_by_patient(
        db, patient_id=current_user.id, skip=skip, limit=limit
    )


@router.post(
    "/",
    response_model=schemas.AppointmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_appointment(
    appointment: schemas.AppointmentCreate,
    db: DbSession,
    current_user: CurrentUserDep,
):
    """
    Create an appointment.
    - Admin: can create for any patient.
    - Patient: can only create for themselves (patient_id must match their own ID).
    """
    if not current_user.is_admin and appointment.patient_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo puedes crear turnos para ti mismo",
        )
    return await appointments_service.create_appointment(
        db, appointment_data=appointment
    )


@router.patch("/{appointment_id}", response_model=schemas.AppointmentResponse)
async def update_appointment(
    appointment_id: int,
    appointment: schemas.AppointmentUpdate,
    db: DbSession,
    current_user: CurrentUserDep,
):
    """
    Update an appointment.
    - Admin: can update any appointment.
    - Patient: can only update their own appointments.
    """
    db_appointment = await appointments_service.get_appointment_by_id(
        db, appointment_id=appointment_id
    )

    if not current_user.is_admin and db_appointment.patient_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para modificar este turno",
        )

    # Patients cannot reassign the appointment to someone else
    if (
        not current_user.is_admin
        and appointment.patient_id is not None
        and appointment.patient_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No puedes reasignar el turno a otro paciente",
        )

    return await appointments_service.update_appointment(
        db, appointment_id=appointment_id, update_data=appointment
    )


@router.delete("/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_appointment(
    appointment_id: int, db: DbSession, current_user: AdminUserDep
):
    """Delete an appointment. Admin only."""
    await appointments_service.delete_appointment(db, appointment_id=appointment_id)
