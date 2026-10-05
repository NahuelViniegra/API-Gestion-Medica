import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_doctor(admin_client: AsyncClient):
    # First, create a specialty
    spec_response = await admin_client.post("/specialties/", json={"name": "Cardiologia"})
    assert spec_response.status_code == 201
    specialty_id = spec_response.json()["id"]

    # Test valid doctor creation
    response = await admin_client.post(
        "/doctors/",
        json={
            "first_name": "Gregory",
            "last_name": "House",
            "registration_num": 12345,
            "specialty_id": specialty_id
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["first_name"] == "Gregory"
    assert data["registration_num"] == 12345
    assert "id" in data
    
    # Test duplicate registration
    response_duplicate = await admin_client.post(
        "/doctors/",
        json={
            "first_name": "James",
            "last_name": "Wilson",
            "registration_num": 12345, # Duplicate
            "specialty_id": specialty_id
        }
    )
    assert response_duplicate.status_code == 400
    assert response_duplicate.json()["detail"] == "El médico ya se encuentra registrado con esa matrícula"

    # Test invalid specialty
    response_invalid_spec = await admin_client.post(
        "/doctors/",
        json={
            "first_name": "Lisa",
            "last_name": "Cuddy",
            "registration_num": 99999,
            "specialty_id": 999 # Invalid
        }
    )
    assert response_invalid_spec.status_code == 400
    assert response_invalid_spec.json()["detail"] == "La especialidad indicada no existe"

@pytest.mark.asyncio
async def test_read_doctors(admin_client: AsyncClient):
    response = await admin_client.get("/doctors/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_read_doctor_by_id(admin_client: AsyncClient):
    # First, create a specialty
    spec_response = await admin_client.post("/specialties/", json={"name": "Neurologia"})
    specialty_id = spec_response.json()["id"]

    # Create doctor
    create_response = await admin_client.post(
        "/doctors/",
        json={
            "first_name": "Eric",
            "last_name": "Foreman",
            "registration_num": 11111,
            "specialty_id": specialty_id
        }
    )
    doctor_id = create_response.json()["id"]
    
    # Now find it
    response = await admin_client.get(f"/doctors/{doctor_id}")
    assert response.status_code == 200
    assert response.json()["id"] == doctor_id

@pytest.mark.asyncio
async def test_read_doctor_not_found(admin_client: AsyncClient):
    response = await admin_client.get("/doctors/9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Médico no encontrado"

@pytest.mark.asyncio
async def test_delete_doctor(admin_client: AsyncClient):
    # First, create a specialty
    spec_response = await admin_client.post("/specialties/", json={"name": "Inmunologia"})
    specialty_id = spec_response.json()["id"]

    # Create a doctor
    create_response = await admin_client.post(
        "/doctors/",
        json={
            "first_name": "Allison",
            "last_name": "Cameron",
            "registration_num": 22222,
            "specialty_id": specialty_id
        }
    )
    doctor_id = create_response.json()["id"]
    
    # Delete it
    delete_response = await admin_client.delete(f"/doctors/{doctor_id}")
    assert delete_response.status_code == 204
    
    # Verify it's gone
    verify_response = await admin_client.get(f"/doctors/{doctor_id}")
    assert verify_response.status_code == 404
