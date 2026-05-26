from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from ..core.transactions import commit_or_rollback
from ..repositories import doctors as doctors_repo
from ..repositories import specialties as specialties_repo


async def get_doctors(db: AsyncSession, skip: int = 0, limit: int = 100):
    return await doctors_repo.get_doctors(db, skip=skip, limit=limit)


async def get_doctor_by_id(db: AsyncSession, doctor_id: int):
    doctor = await doctors_repo.get_doctor_by_id(db, doctor_id=doctor_id)
    if not doctor:
        raise HTTPException(status_code=404, detail="Médico no encontrado")
    return doctor


async def create_doctor(db: AsyncSession, doctor_data: schemas.DoctorCreate):
    existing_doctor = await doctors_repo.get_doctor_by_registration_num(
        db, registration_num=doctor_data.registration_num
    )
    if existing_doctor:
        raise HTTPException(
            status_code=400,
            detail="El médico ya se encuentra registrado con esa matrícula",
        )

    specialty = await specialties_repo.get_specialty_by_id(
        db, specialty_id=doctor_data.specialty_id
    )
    if not specialty:
        raise HTTPException(status_code=400, detail="La especialidad indicada no existe")

    db_doctor = await doctors_repo.create_doctor(db, doctor_data=doctor_data)
    await commit_or_rollback(db)
    return db_doctor


async def update_doctor(
    db: AsyncSession, doctor_id: int, update_data: schemas.DoctorUpdate
):
    db_doctor = await doctors_repo.get_doctor_by_id(db, doctor_id=doctor_id)
    if not db_doctor:
        raise HTTPException(status_code=404, detail="Médico no encontrado")

    if update_data.registration_num and update_data.registration_num != db_doctor.registration_num:
        existing = await doctors_repo.get_doctor_by_registration_num(
            db, registration_num=update_data.registration_num
        )
        if existing:
            raise HTTPException(
                status_code=400,
                detail="Ya existe un médico con esa matrícula",
            )

    if update_data.specialty_id:
        specialty = await specialties_repo.get_specialty_by_id(
            db, specialty_id=update_data.specialty_id
        )
        if not specialty:
            raise HTTPException(status_code=400, detail="La especialidad indicada no existe")

    updated_doctor = await doctors_repo.update_doctor(
        db, db_doctor=db_doctor, update_data=update_data
    )
    await commit_or_rollback(db)
    return updated_doctor


async def delete_doctor(db: AsyncSession, doctor_id: int):
    db_doctor = await doctors_repo.get_doctor_by_id(db, doctor_id=doctor_id)
    if not db_doctor:
        raise HTTPException(status_code=404, detail="Médico no encontrado")
    await doctors_repo.delete_doctor(db, db_doctor=db_doctor)
    await commit_or_rollback(db)
