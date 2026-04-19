from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from .. import models, schemas


async def get_doctors(db: AsyncSession, skip: int = 0, limit: int = 100):
    result = await db.execute(
        select(models.Doctor)
        .options(selectinload(models.Doctor.specialty))
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


async def get_doctor_by_id(db: AsyncSession, doctor_id: int):
    result = await db.execute(
        select(models.Doctor)
        .options(selectinload(models.Doctor.specialty))
        .where(models.Doctor.id == doctor_id)
    )
    return result.scalars().first()


async def get_doctor_by_registration_num(db: AsyncSession, registration_num: int):
    result = await db.execute(
        select(models.Doctor)
        .options(selectinload(models.Doctor.specialty))
        .where(models.Doctor.registration_num == registration_num)
    )
    return result.scalars().first()


async def create_doctor(db: AsyncSession, doctor_data: schemas.DoctorCreate):
    db_doctor = models.Doctor(**doctor_data.model_dump())
    db.add(db_doctor)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    # Reload relation details after commit
    result = await db.execute(
        select(models.Doctor)
        .options(selectinload(models.Doctor.specialty))
        .where(models.Doctor.id == db_doctor.id)
    )
    return result.scalars().first()


async def update_doctor(
    db: AsyncSession, db_doctor: models.Doctor, update_data: schemas.DoctorUpdate
):
    update_fields = update_data.model_dump(exclude_unset=True)
    for field, value in update_fields.items():
        setattr(db_doctor, field, value)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    # Reload with relationship
    result = await db.execute(
        select(models.Doctor)
        .options(selectinload(models.Doctor.specialty))
        .where(models.Doctor.id == db_doctor.id)
    )
    return result.scalars().first()


async def delete_doctor(db: AsyncSession, db_doctor: models.Doctor):
    await db.delete(db_doctor)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise
