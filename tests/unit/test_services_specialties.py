import pytest
from fastapi import HTTPException
from app.services import specialties as specialties_service
from app import schemas

@pytest.mark.asyncio
async def test_get_specialties(mocker):
    mock_db = mocker.AsyncMock()
    mock_repo_get = mocker.patch("app.services.specialties.specialties_repo.get_specialties", return_value=[{"id": 1, "name": "Cardiologia"}])

    result = await specialties_service.get_specialties(mock_db)

    assert result == [{"id": 1, "name": "Cardiologia"}]
    mock_repo_get.assert_called_once_with(mock_db, skip=0, limit=100)

@pytest.mark.asyncio
async def test_get_specialty_by_id_found(mocker):
    mock_db = mocker.AsyncMock()
    mock_spec = mocker.Mock()
    mocker.patch("app.services.specialties.specialties_repo.get_specialty_by_id", return_value=mock_spec)

    result = await specialties_service.get_specialty_by_id(mock_db, 1)
    assert result == mock_spec

@pytest.mark.asyncio
async def test_get_specialty_by_id_not_found(mocker):
    mock_db = mocker.AsyncMock()
    mocker.patch("app.services.specialties.specialties_repo.get_specialty_by_id", return_value=None)

    with pytest.raises(HTTPException) as exc_info:
        await specialties_service.get_specialty_by_id(mock_db, 1)
        
    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Especialidad no encontrada"

@pytest.mark.asyncio
async def test_create_specialty(mocker):
    mock_db = mocker.AsyncMock()
    spec_data = schemas.SpecialtyCreate(name="Cardiologia")
    mock_spec = mocker.Mock()
    
    mock_repo_create = mocker.patch("app.services.specialties.specialties_repo.create_specialty", return_value=mock_spec)

    result = await specialties_service.create_specialty(mock_db, spec_data)

    assert result == mock_spec
    mock_repo_create.assert_called_once_with(mock_db, specialty_data=spec_data)
