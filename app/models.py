from sqlalchemy import ForeignKey, String, Integer, Date, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import List
from datetime import date, time

from .database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(50))
    last_name: Mapped[str] = mapped_column(String(50))
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)

    # Simple boolean if it's patient or admin, or just treat all users as patients for basic CRUD
    is_admin: Mapped[bool] = mapped_column(default=False)

    appointments: Mapped[List["Appointment"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan"
    )


class Specialty(Base):
    __tablename__ = "specialties"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)

    doctors: Mapped[List["Doctor"]] = relationship(back_populates="specialty")


class Doctor(Base):
    __tablename__ = "doctors"

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(50))
    last_name: Mapped[str] = mapped_column(String(50))
    registration_num: Mapped[int] = mapped_column(
        Integer, unique=True, index=True
    )  # Matrícula

    specialty_id: Mapped[int] = mapped_column(ForeignKey("specialties.id"))
    specialty: Mapped["Specialty"] = relationship(back_populates="doctors")

    appointments: Mapped[List["Appointment"]] = relationship(
        back_populates="doctor", cascade="all, delete-orphan"
    )


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_date: Mapped[date] = mapped_column(Date)
    appointment_time: Mapped[time] = mapped_column(Time)

    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    patient: Mapped["User"] = relationship(back_populates="appointments")

    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"))
    doctor: Mapped["Doctor"] = relationship(back_populates="appointments")
