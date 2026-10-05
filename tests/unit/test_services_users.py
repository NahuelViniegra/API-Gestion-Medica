import pytest
from fastapi import HTTPException
from app.services import users as users_service
from app import schemas

@pytest.mark.asyncio
async def test_get_users(mocker):
    # Arrange
    mock_db = mocker.AsyncMock()
    mock_repo_get_users = mocker.patch("app.services.users.users_repo.get_users", return_value=[{"id": 1, "name": "Test"}])

    # Act
    result = await users_service.get_users(mock_db)

    # Assert
    assert result == [{"id": 1, "name": "Test"}]
    mock_repo_get_users.assert_called_once_with(mock_db, skip=0, limit=100)

@pytest.mark.asyncio
async def test_get_user_by_id_found(mocker):
    mock_db = mocker.AsyncMock()
    mock_user = mocker.Mock()
    mocker.patch("app.services.users.users_repo.get_user_by_id", return_value=mock_user)

    result = await users_service.get_user_by_id(mock_db, 1)

    assert result == mock_user

@pytest.mark.asyncio
async def test_get_user_by_id_not_found(mocker):
    mock_db = mocker.AsyncMock()
    mocker.patch("app.services.users.users_repo.get_user_by_id", return_value=None)

    with pytest.raises(HTTPException) as exc_info:
        await users_service.get_user_by_id(mock_db, 1)
        
    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Paciente no encontrado"

@pytest.mark.asyncio
async def test_create_user_success(mocker):
    mock_db = mocker.AsyncMock()
    user_data = schemas.UserCreate(email="test@test.com", password="pwd", first_name="Alice", last_name="Bob", phone="123")
    mock_user = mocker.Mock()
    
    mocker.patch("app.services.users.users_repo.get_user_by_email", return_value=None)
    mock_repo_create = mocker.patch("app.services.users.users_repo.create_user", return_value=mock_user)

    result = await users_service.create_user(mock_db, user_data)

    assert result == mock_user
    mock_repo_create.assert_called_once()
    kwargs = mock_repo_create.call_args.kwargs
    assert kwargs["user_data"] == user_data
    # El alta administrada guarda un hash (nunca una contraseña en claro).
    assert kwargs["hashed_password"].startswith("$2")

@pytest.mark.asyncio
async def test_create_user_existing_email(mocker):
    mock_db = mocker.AsyncMock()
    user_data = schemas.UserCreate(email="test@test.com", password="pwd", first_name="Alice", last_name="Bob", phone="123")
    
    mocker.patch("app.services.users.users_repo.get_user_by_email", return_value=mocker.Mock())

    with pytest.raises(HTTPException) as exc_info:
        await users_service.create_user(mock_db, user_data)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "El email ya se encuentra registrado"
