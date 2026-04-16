from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from .. import schemas
from ..repositories import doctors as doctors_repo
from ..repositories import specialties as specialties_repo


async def get_doctors(db: AsyncSession, skip: int = 0, limit: int = 100):
    return await doctors_repo.get_doctors(db, skip=skip, limit=limit)


async def get_doctor_by_id(db: AsyncSession, doctor_id: int):
    doctor = await doctors_repo.get_doctor_by_id(db, doctor_id=doctor_id)
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return doctor


async def create_doctor(db: AsyncSession, doctor_data: schemas.DoctorCreate):
    # Verify the doctor is not already registered
    existing_doctor = await doctors_repo.get_doctor_by_registration_num(db, registration_num=doctor_data.registration_num)
    if existing_doctor:
        raise HTTPException(
            status_code=400, 
            detail="El médico ya se encuentra registrado"
        )

    # Verify the specialty exists
    specialty = await specialties_repo.get_specialty_by_id(
        db, specialty_id=doctor_data.specialty_id
    )
    if not specialty:
        raise HTTPException(status_code=400, detail="Specialty does not exist")

    return await doctors_repo.create_doctor(db, doctor_data=doctor_data)
