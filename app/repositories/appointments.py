from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from datetime import date, time

from .. import models, schemas


def _with_relations():
    """Reusable eager-load options for appointments."""
    return [
        selectinload(models.Appointment.doctor).selectinload(models.Doctor.specialty),
        selectinload(models.Appointment.patient),
    ]


async def get_appointments(db: AsyncSession, skip: int = 0, limit: int = 100):
    query = (
        select(models.Appointment)
        .options(*_with_relations())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(query)
    return result.scalars().all()


async def get_appointments_by_patient(
    db: AsyncSession, patient_id: int, skip: int = 0, limit: int = 100
):
    """Get appointments belonging to a specific patient."""
    query = (
        select(models.Appointment)
        .options(*_with_relations())
        .where(models.Appointment.patient_id == patient_id)
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(query)
    return result.scalars().all()


async def get_appointment_by_id(db: AsyncSession, appointment_id: int):
    result = await db.execute(
        select(models.Appointment)
        .options(*_with_relations())
        .where(models.Appointment.id == appointment_id)
    )
    return result.scalars().first()


async def get_conflicting_appointment(
    db: AsyncSession,
    doctor_id: int,
    appointment_date: date,
    appointment_time: time,
    exclude_id: int | None = None,
):
    """Check if a doctor already has an appointment at that exact date+time."""
    query = select(models.Appointment).where(
        models.Appointment.doctor_id == doctor_id,
        models.Appointment.appointment_date == appointment_date,
        models.Appointment.appointment_time == appointment_time,
    )
    if exclude_id is not None:
        query = query.where(models.Appointment.id != exclude_id)
    result = await db.execute(query)
    return result.scalars().first()


async def create_appointment(
    db: AsyncSession, appointment_data: schemas.AppointmentCreate
):
    db_appointment = models.Appointment(**appointment_data.model_dump())
    db.add(db_appointment)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    # Reload with relations
    result = await db.execute(
        select(models.Appointment)
        .options(*_with_relations())
        .where(models.Appointment.id == db_appointment.id)
    )
    return result.scalars().first()


async def update_appointment(
    db: AsyncSession,
    db_appointment: models.Appointment,
    update_data: schemas.AppointmentUpdate,
):
    update_fields = update_data.model_dump(exclude_unset=True)
    for field, value in update_fields.items():
        setattr(db_appointment, field, value)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    # Reload with relations
    result = await db.execute(
        select(models.Appointment)
        .options(*_with_relations())
        .where(models.Appointment.id == db_appointment.id)
    )
    return result.scalars().first()


async def delete_appointment(db: AsyncSession, db_appointment: models.Appointment):
    await db.delete(db_appointment)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise
