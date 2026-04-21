import pytest
from fastapi import HTTPException
from app.services import doctors as doctors_service
from app import schemas

@pytest.mark.asyncio
async def test_get_doctors(mocker):
    mock_db = mocker.AsyncMock()
    mock_repo_get = mocker.patch("app.services.doctors.doctors_repo.get_doctors", return_value=[{"id": 1, "first_name": "Gregory", "last_name": "House"}])

    result = await doctors_service.get_doctors(mock_db)

    assert result == [{"id": 1, "first_name": "Gregory", "last_name": "House"}]
    mock_repo_get.assert_called_once_with(mock_db, skip=0, limit=100)

@pytest.mark.asyncio
async def test_get_doctor_by_id_found(mocker):
    mock_db = mocker.AsyncMock()
    mock_doctor = mocker.Mock()
    mocker.patch("app.services.doctors.doctors_repo.get_doctor_by_id", return_value=mock_doctor)

    result = await doctors_service.get_doctor_by_id(mock_db, 1)
    assert result == mock_doctor

@pytest.mark.asyncio
async def test_get_doctor_by_id_not_found(mocker):
    mock_db = mocker.AsyncMock()
    mocker.patch("app.services.doctors.doctors_repo.get_doctor_by_id", return_value=None)

    with pytest.raises(HTTPException) as exc_info:
        await doctors_service.get_doctor_by_id(mock_db, 1)
        
    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Médico no encontrado"

@pytest.mark.asyncio
async def test_create_doctor_success(mocker):
    mock_db = mocker.AsyncMock()
    doctor_data = schemas.DoctorCreate(first_name="Gregory", last_name="House", registration_num=12345, specialty_id=1)
    mock_doctor = mocker.Mock()
    
    mocker.patch("app.services.doctors.doctors_repo.get_doctor_by_registration_num", return_value=None)
    mocker.patch("app.services.doctors.specialties_repo.get_specialty_by_id", return_value=mocker.Mock())
    mock_repo_create = mocker.patch("app.services.doctors.doctors_repo.create_doctor", return_value=mock_doctor)

    result = await doctors_service.create_doctor(mock_db, doctor_data)

    assert result == mock_doctor
    mock_repo_create.assert_called_once_with(mock_db, doctor_data=doctor_data)

@pytest.mark.asyncio
async def test_create_doctor_duplicate_registration(mocker):
    mock_db = mocker.AsyncMock()
    doctor_data = schemas.DoctorCreate(first_name="Gregory", last_name="House", registration_num=12345, specialty_id=1)
    
    mocker.patch("app.services.doctors.doctors_repo.get_doctor_by_registration_num", return_value=mocker.Mock())

    with pytest.raises(HTTPException) as exc_info:
        await doctors_service.create_doctor(mock_db, doctor_data)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "El médico ya se encuentra registrado con esa matrícula"

@pytest.mark.asyncio
async def test_create_doctor_invalid_specialty(mocker):
    mock_db = mocker.AsyncMock()
    doctor_data = schemas.DoctorCreate(first_name="Gregory", last_name="House", registration_num=12345, specialty_id=999)
    
    mocker.patch("app.services.doctors.doctors_repo.get_doctor_by_registration_num", return_value=None)
    mocker.patch("app.services.doctors.specialties_repo.get_specialty_by_id", return_value=None)

    with pytest.raises(HTTPException) as exc_info:
        await doctors_service.create_doctor(mock_db, doctor_data)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "La especialidad indicada no existe"
