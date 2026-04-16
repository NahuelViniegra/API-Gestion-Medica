from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from .. import schemas
from ..repositories import appointments as appointments_repo
from ..repositories import users as users_repo
from ..repositories import doctors as doctors_repo


async def get_appointments(db: AsyncSession, skip: int = 0, limit: int = 100):
    return await appointments_repo.get_appointments(db, skip=skip, limit=limit)


async def create_appointment(
    db: AsyncSession, appointment_data: schemas.AppointmentCreate
):
    # Verify patient
    patient = await users_repo.get_user_by_id(db, user_id=appointment_data.patient_id)
    if not patient:
        raise HTTPException(status_code=400, detail="Patient not found")

    # Verify doctor
    doctor = await doctors_repo.get_doctor_by_id(
        db, doctor_id=appointment_data.doctor_id
    )
    if not doctor:
        raise HTTPException(status_code=400, detail="Doctor not found")

    return await appointments_repo.create_appointment(
        db, appointment_data=appointment_data
    )
