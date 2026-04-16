from typing import Annotated, List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import schemas
from ..database import get_db
from ..services import specialties as specialties_service

router = APIRouter(prefix="/specialties", tags=["Specialties"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=List[schemas.SpecialtyResponse])
async def read_specialties(db: DbSession, skip: int = 0, limit: int = 100):
    return await specialties_service.get_specialties(db, skip=skip, limit=limit)


@router.post(
    "/", response_model=schemas.SpecialtyResponse, status_code=status.HTTP_201_CREATED
)
async def create_specialty(specialty: schemas.SpecialtyCreate, db: DbSession):
    return await specialties_service.create_specialty(db, specialty_data=specialty)
