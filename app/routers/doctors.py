from typing import Annotated, List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from ..core.database import get_db
from ..core.security import CurrentUserDep, AdminUserDep
from ..services import doctors as doctors_service

router = APIRouter(prefix="/doctors", tags=["Doctors"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=List[schemas.DoctorResponse])
async def read_doctors(
    current_user: CurrentUserDep, db: DbSession, skip: int = 0, limit: int = 100
):
    return await doctors_service.get_doctors(db, skip=skip, limit=limit)


@router.post(
    "/", response_model=schemas.DoctorResponse, status_code=status.HTTP_201_CREATED
)
async def create_doctor(
    doctor: schemas.DoctorCreate, db: DbSession, current_user: AdminUserDep
):
    return await doctors_service.create_doctor(db, doctor_data=doctor)


@router.get("/{doctor_id}", response_model=schemas.DoctorResponse)
async def read_doctor(doctor_id: int, db: DbSession, current_user: CurrentUserDep):
    return await doctors_service.get_doctor_by_id(db, doctor_id=doctor_id)


@router.patch("/{doctor_id}", response_model=schemas.DoctorResponse)
async def update_doctor(
    doctor_id: int,
    doctor: schemas.DoctorUpdate,
    db: DbSession,
    current_user: AdminUserDep,
):
    return await doctors_service.update_doctor(
        db, doctor_id=doctor_id, update_data=doctor
    )


@router.delete("/{doctor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_doctor(
    doctor_id: int, db: DbSession, current_user: AdminUserDep
):
    await doctors_service.delete_doctor(db, doctor_id=doctor_id)
