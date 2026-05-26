from datetime import date

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from ..core.transactions import commit_or_rollback
from ..repositories import appointments as appointments_repo
from ..repositories import doctors as doctors_repo
from ..repositories import users as users_repo


async def get_appointments(db: AsyncSession, skip: int = 0, limit: int = 100):
    return await appointments_repo.get_appointments(db, skip=skip, limit=limit)


async def get_appointments_by_patient(
    db: AsyncSession, patient_id: int, skip: int = 0, limit: int = 100
):
    """Get appointments filtered by patient ID."""
    return await appointments_repo.get_appointments_by_patient(
        db, patient_id=patient_id, skip=skip, limit=limit
    )


async def get_appointment_by_id(db: AsyncSession, appointment_id: int):
    """Get a single appointment by ID, raising 404 if not found."""
    db_appointment = await appointments_repo.get_appointment_by_id(
        db, appointment_id=appointment_id
    )
    if not db_appointment:
        raise HTTPException(status_code=404, detail="Turno no encontrado")
    return db_appointment


async def create_appointment(
    db: AsyncSession, appointment_data: schemas.AppointmentCreate
):
    if appointment_data.appointment_date < date.today():
        raise HTTPException(
            status_code=400,
            detail="No se pueden registrar turnos en fechas que ya pasaron",
        )

    patient = await users_repo.get_user_by_id(db, user_id=appointment_data.patient_id)
    if not patient:
        raise HTTPException(status_code=400, detail="Paciente no encontrado")

    doctor = await doctors_repo.get_doctor_by_id(db, doctor_id=appointment_data.doctor_id)
    if not doctor:
        raise HTTPException(status_code=400, detail="Médico no encontrado")

    conflict = await appointments_repo.get_conflicting_appointment(
        db,
        doctor_id=appointment_data.doctor_id,
        appointment_date=appointment_data.appointment_date,
        appointment_time=appointment_data.appointment_time,
    )
    if conflict:
        raise HTTPException(
            status_code=400,
            detail="El médico ya tiene un turno asignado en ese día y horario",
        )

    db_appointment = await appointments_repo.create_appointment(
        db, appointment_data=appointment_data
    )
    await commit_or_rollback(db)
    return db_appointment


async def update_appointment(
    db: AsyncSession, appointment_id: int, update_data: schemas.AppointmentUpdate
):
    db_appointment = await appointments_repo.get_appointment_by_id(
        db, appointment_id=appointment_id
    )
    if not db_appointment:
        raise HTTPException(status_code=404, detail="Turno no encontrado")

    update_fields = update_data.model_dump(exclude_unset=True)
    new_date = update_fields.get("appointment_date", db_appointment.appointment_date)
    new_time = update_fields.get("appointment_time", db_appointment.appointment_time)
    new_doctor = update_fields.get("doctor_id", db_appointment.doctor_id)

    if (
        "appointment_date" in update_fields
        or "appointment_time" in update_fields
        or "doctor_id" in update_fields
    ):
        if new_date < date.today():
            raise HTTPException(
                status_code=400,
                detail="No se pueden registrar turnos en fechas que ya pasaron",
            )
        conflict = await appointments_repo.get_conflicting_appointment(
            db,
            doctor_id=new_doctor,
            appointment_date=new_date,
            appointment_time=new_time,
            exclude_id=appointment_id,
        )
        if conflict:
            raise HTTPException(
                status_code=400,
                detail="El médico ya tiene un turno asignado en ese día y horario",
            )

    updated_appointment = await appointments_repo.update_appointment(
        db, db_appointment=db_appointment, update_data=update_data
    )
    await commit_or_rollback(db)
    return updated_appointment


async def delete_appointment(db: AsyncSession, appointment_id: int):
    db_appointment = await appointments_repo.get_appointment_by_id(
        db, appointment_id=appointment_id
    )
    if not db_appointment:
        raise HTTPException(status_code=404, detail="Turno no encontrado")
    await appointments_repo.delete_appointment(db, db_appointment=db_appointment)
    await commit_or_rollback(db)
