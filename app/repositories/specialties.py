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
    await db.commit()
    await db.refresh(db_specialty)
    return db_specialty
