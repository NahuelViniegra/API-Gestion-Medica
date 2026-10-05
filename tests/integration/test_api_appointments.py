import pytest
from httpx import AsyncClient
from datetime import date, timedelta, time

@pytest.mark.asyncio
async def test_create_appointment(admin_client: AsyncClient):
    # Setup: Create specialty, doctor, and patient
    spec_response = await admin_client.post("/specialties/", json={"name": "General"})
    specialty_id = spec_response.json()["id"]

    doc_response = await admin_client.post("/doctors/", json={"first_name": "John", "last_name": "Doe", "registration_num": 55555, "specialty_id": specialty_id})
    doctor_id = doc_response.json()["id"]

    patient_response = await admin_client.post("/users/", json={"email": "patient@test.com", "password": "pwd", "first_name": "Jane", "last_name": "Smith", "phone": "123"})
    patient_id = patient_response.json()["id"]

    # Test create valid appointment
    future_date = (date.today() + timedelta(days=2)).isoformat()
    app_time = time(10, 30).isoformat()
    
    response = await admin_client.post(
        "/appointments/",
        json={
            "appointment_date": future_date,
            "appointment_time": app_time,
            "patient_id": patient_id,
            "doctor_id": doctor_id
        }
    )
    assert response.status_code == 201
    assert "id" in response.json()

    # Test conflict (same doctor, same date/time)
    response_conflict = await admin_client.post(
        "/appointments/",
        json={
            "appointment_date": future_date,
            "appointment_time": app_time,
            "patient_id": patient_id,
            "doctor_id": doctor_id
        }
    )
    assert response_conflict.status_code == 400
    assert response_conflict.json()["detail"] == "El médico ya tiene un turno asignado en ese día y horario"

@pytest.mark.asyncio
async def test_read_appointments(admin_client: AsyncClient):
    response = await admin_client.get("/appointments/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_delete_appointment(admin_client: AsyncClient):
    # Setup
    spec_response = await admin_client.post("/specialties/", json={"name": "Cirugia"})
    specialty_id = spec_response.json()["id"]

    doc_response = await admin_client.post("/doctors/", json={"first_name": "Jane", "last_name": "Doe", "registration_num": 66666, "specialty_id": specialty_id})
    doctor_id = doc_response.json()["id"]

    patient_response = await admin_client.post("/users/", json={"email": "delpatient@test.com", "password": "pwd", "first_name": "Del", "last_name": "User", "phone": "123"})
    patient_id = patient_response.json()["id"]

    future_date = (date.today() + timedelta(days=5)).isoformat()
    
    app_response = await admin_client.post(
        "/appointments/",
        json={
            "appointment_date": future_date,
            "appointment_time": "14:00:00",
            "patient_id": patient_id,
            "doctor_id": doctor_id
        }
    )
    app_id = app_response.json()["id"]
    
    # Delete it
    delete_response = await admin_client.delete(f"/appointments/{app_id}")
    assert delete_response.status_code == 204
