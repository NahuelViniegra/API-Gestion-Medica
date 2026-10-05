import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_user(admin_client: AsyncClient):
    # Test valid user creation
    response = await admin_client.post(
        "/users/",
        json={
            "email": "integration@test.com",
            "password": "strongpassword123",
            "first_name": "Integration",
            "last_name": "Test",
            "phone": "123456789"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "integration@test.com"
    assert data["first_name"] == "Integration"
    assert "id" in data
    
    # Test duplicate email
    response_duplicate = await admin_client.post(
        "/users/",
        json={
            "email": "integration@test.com",
            "password": "anotherpassword",
            "first_name": "Duplicate",
            "last_name": "User",
            "phone": "987654321"
        }
    )
    assert response_duplicate.status_code == 400
    assert response_duplicate.json()["detail"] == "El email ya se encuentra registrado"

@pytest.mark.asyncio
async def test_read_users(admin_client: AsyncClient):
    response = await admin_client.get("/users/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_read_user_by_id(admin_client: AsyncClient):
    # First create a user
    create_response = await admin_client.post(
        "/users/",
        json={
            "email": "findme@test.com",
            "password": "pwd",
            "first_name": "Find",
            "last_name": "Me",
            "phone": "111"
        }
    )
    user_id = create_response.json()["id"]
    
    # Now find it
    response = await admin_client.get(f"/users/{user_id}")
    assert response.status_code == 200
    assert response.json()["id"] == user_id

@pytest.mark.asyncio
async def test_read_user_not_found(admin_client: AsyncClient):
    response = await admin_client.get("/users/9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Paciente no encontrado"

@pytest.mark.asyncio
async def test_delete_user(admin_client: AsyncClient):
    # First create a user
    create_response = await admin_client.post(
        "/users/",
        json={
            "email": "delete@test.com",
            "password": "pwd",
            "first_name": "Delete",
            "last_name": "Me",
            "phone": "111"
        }
    )
    user_id = create_response.json()["id"]
    
    # Delete it
    delete_response = await admin_client.delete(f"/users/{user_id}")
    assert delete_response.status_code == 204
    
    # Verify it's gone
    verify_response = await admin_client.get(f"/users/{user_id}")
    assert verify_response.status_code == 404
