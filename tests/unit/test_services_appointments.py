import pytest
from datetime import date, timedelta, time
from fastapi import HTTPException
from app.services import appointments as appointments_service
from app import schemas

@pytest.mark.asyncio
async def test_create_appointment_success(mocker):
    mock_db = mocker.AsyncMock()
    future_date = date.today() + timedelta(days=1)
    app_data = schemas.AppointmentCreate(appointment_date=future_date, appointment_time=time(10, 0), patient_id=1, doctor_id=1)
    
    mock_app = mocker.Mock()
    
    mocker.patch("app.services.appointments.users_repo.get_user_by_id", return_value=mocker.Mock())
    mocker.patch("app.services.appointments.doctors_repo.get_doctor_by_id", return_value=mocker.Mock())
    mocker.patch("app.services.appointments.appointments_repo.get_conflicting_appointment", return_value=None)
    mock_repo_create = mocker.patch("app.services.appointments.appointments_repo.create_appointment", return_value=mock_app)

    result = await appointments_service.create_appointment(mock_db, app_data)

    assert result == mock_app
    mock_repo_create.assert_called_once_with(mock_db, appointment_data=app_data)

@pytest.mark.asyncio
async def test_create_appointment_past_date(mocker):
    mock_db = mocker.AsyncMock()
    past_date = date.today() - timedelta(days=1)
    app_data = schemas.AppointmentCreate(appointment_date=past_date, appointment_time=time(10, 0), patient_id=1, doctor_id=1)

    with pytest.raises(HTTPException) as exc_info:
        await appointments_service.create_appointment(mock_db, app_data)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "No se pueden registrar turnos en fechas que ya pasaron"

@pytest.mark.asyncio
async def test_create_appointment_conflict(mocker):
    mock_db = mocker.AsyncMock()
    future_date = date.today() + timedelta(days=1)
    app_data = schemas.AppointmentCreate(appointment_date=future_date, appointment_time=time(10, 0), patient_id=1, doctor_id=1)
    
    mocker.patch("app.services.appointments.users_repo.get_user_by_id", return_value=mocker.Mock())
    mocker.patch("app.services.appointments.doctors_repo.get_doctor_by_id", return_value=mocker.Mock())
    mocker.patch("app.services.appointments.appointments_repo.get_conflicting_appointment", return_value=mocker.Mock())

    with pytest.raises(HTTPException) as exc_info:
        await appointments_service.create_appointment(mock_db, app_data)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "El médico ya tiene un turno asignado en ese día y horario"
