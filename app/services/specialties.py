from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from .. import schemas
from ..core.transactions import commit_or_rollback
from ..repositories import specialties as specialties_repo


async def get_specialties(db: AsyncSession, skip: int = 0, limit: int = 100):
    return await specialties_repo.get_specialties(db, skip=skip, limit=limit)


async def get_specialty_by_id(db: AsyncSession, specialty_id: int):
    specialty = await specialties_repo.get_specialty_by_id(db, specialty_id=specialty_id)
    if not specialty:
        raise HTTPException(status_code=404, detail="Especialidad no encontrada")
    return specialty


async def create_specialty(db: AsyncSession, specialty_data: schemas.SpecialtyCreate):
    db_specialty = await specialties_repo.create_specialty(
        db, specialty_data=specialty_data
    )
    await commit_or_rollback(db)
    return db_specialty


async def update_specialty(
    db: AsyncSession, specialty_id: int, update_data: schemas.SpecialtyUpdate
):
    db_specialty = await specialties_repo.get_specialty_by_id(db, specialty_id=specialty_id)
    if not db_specialty:
        raise HTTPException(status_code=404, detail="Especialidad no encontrada")
    updated_specialty = await specialties_repo.update_specialty(
        db, db_specialty=db_specialty, update_data=update_data
    )
    await commit_or_rollback(db)
    return updated_specialty


async def delete_specialty(db: AsyncSession, specialty_id: int):
    db_specialty = await specialties_repo.get_specialty_by_id(db, specialty_id=specialty_id)
    if not db_specialty:
        raise HTTPException(status_code=404, detail="Especialidad no encontrada")
    await specialties_repo.delete_specialty(db, db_specialty=db_specialty)
    await commit_or_rollback(db)
