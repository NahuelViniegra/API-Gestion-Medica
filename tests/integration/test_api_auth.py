import pytest
from httpx import AsyncClient
from datetime import date, timedelta

from tests.conftest import PASSWORD


@pytest.mark.asyncio
async def test_register_creates_non_admin_user(client: AsyncClient):
    response = await client.post(
        "/auth/register",
        json={
            "first_name": "Ana",
            "last_name": "Perez",
            "email": "ana@test.com",
            "password": "secret123",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "ana@test.com"
    assert data["is_admin"] is False
    assert "password" not in data
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    payload = {
        "first_name": "Ana",
        "last_name": "Perez",
        "email": "ana@test.com",
        "password": "secret123",
    }
    assert (await client.post("/auth/register", json=payload)).status_code == 201

    response = await client.post("/auth/register", json=payload)
    assert response.status_code == 400
    assert response.json()["detail"] == "El email ya se encuentra registrado"


@pytest.mark.asyncio
async def test_login_returns_bearer_token(client: AsyncClient, patient_user):
    response = await client.post(
        "/auth/login", data={"username": patient_user.email, "password": PASSWORD}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient, patient_user):
    response = await client.post(
        "/auth/login", data={"username": patient_user.email, "password": "incorrecta"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_unknown_user(client: AsyncClient):
    response = await client.post(
        "/auth/login", data={"username": "nadie@test.com", "password": PASSWORD}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_admin_created_user_cannot_log_in(
    admin_client: AsyncClient,
):
    """Un alta administrada no tiene contraseña conocida: no puede autenticarse."""
    created = await admin_client.post(
        "/users/",
        json={"first_name": "Sin", "last_name": "Clave", "email": "sinclave@test.com"},
    )
    assert created.status_code == 201

    response = await admin_client.post(
        "/auth/login", data={"username": "sinclave@test.com", "password": PASSWORD}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_returns_authenticated_user(
    client: AsyncClient, patient_user, patient_headers
):
    response = await client.get("/users/me", headers=patient_headers)
    assert response.status_code == 200
    assert response.json()["email"] == patient_user.email


@pytest.mark.asyncio
async def test_protected_route_requires_token(client: AsyncClient):
    response = await client.get("/doctors/")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_protected_route_rejects_invalid_token(client: AsyncClient):
    response = await client.get(
        "/doctors/", headers={"Authorization": "Bearer token-invalido"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_patient_cannot_use_admin_routes(
    client: AsyncClient, patient_headers
):
    assert (
        await client.get("/users/", headers=patient_headers)
    ).status_code == 403
    assert (
        await client.post(
            "/specialties/", json={"name": "Cardiologia"}, headers=patient_headers
        )
    ).status_code == 403


async def _create_doctor(admin_client: AsyncClient) -> int:
    specialty = await admin_client.post("/specialties/", json={"name": "Clinica"})
    doctor = await admin_client.post(
        "/doctors/",
        json={
            "first_name": "Gregory",
            "last_name": "House",
            "registration_num": 4321,
            "specialty_id": specialty.json()["id"],
        },
    )
    return doctor.json()["id"]


@pytest.mark.asyncio
async def test_patient_can_only_book_for_themselves(
    admin_client: AsyncClient, patient_user, patient_headers
):
    doctor_id = await _create_doctor(admin_client)
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    other = await admin_client.post(
        "/users/",
        json={"first_name": "Otro", "last_name": "Paciente", "email": "otro@test.com"},
    )

    for_other = await admin_client.post(
        "/appointments/",
        headers=patient_headers,
        json={
            "appointment_date": tomorrow,
            "appointment_time": "09:00:00",
            "patient_id": other.json()["id"],
            "doctor_id": doctor_id,
        },
    )
    assert for_other.status_code == 403

    for_self = await admin_client.post(
        "/appointments/",
        headers=patient_headers,
        json={
            "appointment_date": tomorrow,
            "appointment_time": "09:00:00",
            "patient_id": patient_user.id,
            "doctor_id": doctor_id,
        },
    )
    assert for_self.status_code == 201


@pytest.mark.asyncio
async def test_patient_only_sees_own_appointments(
    admin_client: AsyncClient, patient_user, patient_headers
):
    doctor_id = await _create_doctor(admin_client)
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    other = await admin_client.post(
        "/users/",
        json={"first_name": "Otro", "last_name": "Paciente", "email": "otro@test.com"},
    )
    for patient_id, hour in ((patient_user.id, "09:00:00"), (other.json()["id"], "10:00:00")):
        response = await admin_client.post(
            "/appointments/",
            json={
                "appointment_date": tomorrow,
                "appointment_time": hour,
                "patient_id": patient_id,
                "doctor_id": doctor_id,
            },
        )
        assert response.status_code == 201

    as_patient = await admin_client.get("/appointments/", headers=patient_headers)
    assert [a["patient_id"] for a in as_patient.json()] == [patient_user.id]

    as_admin = await admin_client.get("/appointments/")
    assert len(as_admin.json()) == 2
