from sqlalchemy.ext.asyncio import AsyncSession
from .. import schemas
from ..repositories import specialties as specialties_repo


async def get_specialties(db: AsyncSession, skip: int = 0, limit: int = 100):
    return await specialties_repo.get_specialties(db, skip=skip, limit=limit)


async def create_specialty(db: AsyncSession, specialty_data: schemas.SpecialtyCreate):
    return await specialties_repo.create_specialty(db, specialty_data=specialty_data)
