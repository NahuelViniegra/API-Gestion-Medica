from typing import Annotated, List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from app.core.database import get_db
from app.core.security import CurrentUserDep, AdminUserDep
from ..services import specialties as specialties_service

router = APIRouter(prefix="/specialties", tags=["Specialties"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=List[schemas.SpecialtyResponse])
async def read_specialties(
    current_user: CurrentUserDep, db: DbSession, skip: int = 0, limit: int = 100
):
    return await specialties_service.get_specialties(db, skip=skip, limit=limit)


@router.post(
    "/", response_model=schemas.SpecialtyResponse, status_code=status.HTTP_201_CREATED
)
async def create_specialty(
    specialty: schemas.SpecialtyCreate, db: DbSession, current_user: AdminUserDep
):
    return await specialties_service.create_specialty(db, specialty_data=specialty)


@router.get("/{specialty_id}", response_model=schemas.SpecialtyResponse)
async def read_specialty(
    specialty_id: int, db: DbSession, current_user: CurrentUserDep
):
    return await specialties_service.get_specialty_by_id(
        db, specialty_id=specialty_id
    )


@router.patch("/{specialty_id}", response_model=schemas.SpecialtyResponse)
async def update_specialty(
    specialty_id: int,
    specialty: schemas.SpecialtyUpdate,
    db: DbSession,
    current_user: AdminUserDep,
):
    return await specialties_service.update_specialty(
        db, specialty_id=specialty_id, update_data=specialty
    )


@router.delete("/{specialty_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_specialty(
    specialty_id: int, db: DbSession, current_user: AdminUserDep
):
    await specialties_service.delete_specialty(db, specialty_id=specialty_id)
