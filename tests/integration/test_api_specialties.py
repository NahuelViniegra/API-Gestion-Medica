import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_specialty(admin_client: AsyncClient):
    response = await admin_client.post(
        "/specialties/",
        json={"name": "Pediatria"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Pediatria"
    assert "id" in data

@pytest.mark.asyncio
async def test_read_specialties(admin_client: AsyncClient):
    response = await admin_client.get("/specialties/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_read_specialty_by_id(admin_client: AsyncClient):
    # First create
    create_response = await admin_client.post(
        "/specialties/",
        json={"name": "Traumatologia"}
    )
    spec_id = create_response.json()["id"]
    
    # Now read
    response = await admin_client.get(f"/specialties/{spec_id}")
    assert response.status_code == 200
    assert response.json()["id"] == spec_id

@pytest.mark.asyncio
async def test_delete_specialty(admin_client: AsyncClient):
    # First create
    create_response = await admin_client.post(
        "/specialties/",
        json={"name": "Odontologia"}
    )
    spec_id = create_response.json()["id"]
    
    # Delete it
    delete_response = await admin_client.delete(f"/specialties/{spec_id}")
    assert delete_response.status_code == 204
    
    # Verify it's gone
    verify_response = await admin_client.get(f"/specialties/{spec_id}")
    assert verify_response.status_code == 404
