from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from .. import models, schemas


async def get_appointments(db: AsyncSession, skip: int = 0, limit: int = 100):
    query = (
        select(models.Appointment)
        .options(
            selectinload(models.Appointment.doctor).selectinload(
                models.Doctor.specialty
            ),
            selectinload(models.Appointment.patient),
        )
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(query)
    return result.scalars().all()


async def create_appointment(
    db: AsyncSession, appointment_data: schemas.AppointmentCreate
):
    db_appointment = models.Appointment(**appointment_data.model_dump())
    db.add(db_appointment)
    await db.commit()

    # Reload relation details
    query = (
        select(models.Appointment)
        .options(
            selectinload(models.Appointment.doctor).selectinload(
                models.Doctor.specialty
            ),
            selectinload(models.Appointment.patient),
        )
        .where(models.Appointment.id == db_appointment.id)
    )
    result = await db.execute(query)
    return result.scalars().first()
