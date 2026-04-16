from pydantic import BaseModel, ConfigDict, Field, EmailStr
from datetime import date, time
from typing import Optional


# ----- SPECIALTIES -----
class SpecialtyBase(BaseModel):
    name: str = Field(min_length=2, max_length=100)


class SpecialtyCreate(SpecialtyBase):
    pass


class SpecialtyResponse(SpecialtyBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


# ----- DOCTORS -----
class DoctorBase(BaseModel):
    first_name: str = Field(min_length=2, max_length=50)
    last_name: str = Field(min_length=2, max_length=50)
    registration_num: int = Field(gt=0)
    specialty_id: int


class DoctorCreate(DoctorBase):
    pass


class DoctorResponse(DoctorBase):
    id: int
    specialty: Optional[SpecialtyResponse] = None

    model_config = ConfigDict(from_attributes=True)


# ----- USERS -----
class UserBase(BaseModel):
    first_name: str = Field(min_length=2, max_length=50)
    last_name: str = Field(min_length=2, max_length=50)
    email: EmailStr
    is_admin: bool = False


class UserCreate(UserBase):
    pass


class UserResponse(UserBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


# ----- APPOINTMENTS -----
class AppointmentBase(BaseModel):
    appointment_date: date
    appointment_time: time
    patient_id: int
    doctor_id: int


class AppointmentCreate(AppointmentBase):
    pass


class AppointmentResponse(AppointmentBase):
    id: int
    doctor: Optional[DoctorResponse] = None
    patient: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)
