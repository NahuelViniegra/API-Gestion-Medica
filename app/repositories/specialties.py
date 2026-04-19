from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from .. import models, schemas


async def get_specialties(db: AsyncSession, skip: int = 0, limit: int = 100):
    result = await db.execute(select(models.Specialty).offset(skip).limit(limit))
    return result.scalars().all()


async def get_specialty_by_id(db: AsyncSession, specialty_id: int):
    result = await db.execute(
        select(models.Specialty).where(models.Specialty.id == specialty_id)
    )
    return result.scalars().first()


async def create_specialty(db: AsyncSession, specialty_data: schemas.SpecialtyCreate):
    db_specialty = models.Specialty(**specialty_data.model_dump())
    db.add(db_specialty)
    try:
        await db.commit()
        await db.refresh(db_specialty)
    except Exception:
        await db.rollback()
        raise
    return db_specialty


async def update_specialty(
    db: AsyncSession, db_specialty: models.Specialty, update_data: schemas.SpecialtyUpdate
):
    update_fields = update_data.model_dump(exclude_unset=True)
    for field, value in update_fields.items():
        setattr(db_specialty, field, value)
    try:
        await db.commit()
        await db.refresh(db_specialty)
    except Exception:
        await db.rollback()
        raise
    return db_specialty


async def delete_specialty(db: AsyncSession, db_specialty: models.Specialty):
    await db.delete(db_specialty)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise
