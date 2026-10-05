"""Actualizaciones (PATCH), borrados y casos de error de cada recurso."""
from datetime import date, timedelta

import pytest
from httpx import AsyncClient


async def _specialty(client: AsyncClient, name: str = "Clinica") -> int:
    response = await client.post("/specialties/", json={"name": name})
    assert response.status_code == 201
    return response.json()["id"]


async def _doctor(client: AsyncClient, specialty_id: int, registration_num: int = 1000) -> int:
    response = await client.post(
        "/doctors/",
        json={
            "first_name": "Gregory",
            "last_name": "House",
            "registration_num": registration_num,
            "specialty_id": specialty_id,
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


async def _patient(client: AsyncClient, email: str = "paciente1@test.com") -> int:
    response = await client.post(
        "/users/",
        json={"first_name": "Paciente", "last_name": "Uno", "email": email},
    )
    assert response.status_code == 201
    return response.json()["id"]


def _in_days(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


# ----- Specialties -----

@pytest.mark.asyncio
async def test_update_specialty(admin_client: AsyncClient):
    specialty_id = await _specialty(admin_client)
    response = await admin_client.patch(
        f"/specialties/{specialty_id}", json={"name": "Neurologia"}
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Neurologia"


@pytest.mark.asyncio
async def test_update_specialty_not_found(admin_client: AsyncClient):
    response = await admin_client.patch("/specialties/9999", json={"name": "Nada"})
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_specialty_not_found(admin_client: AsyncClient):
    assert (await admin_client.delete("/specialties/9999")).status_code == 404


# ----- Doctors -----

@pytest.mark.asyncio
async def test_update_doctor(admin_client: AsyncClient):
    specialty_id = await _specialty(admin_client)
    new_specialty_id = await _specialty(admin_client, "Pediatria")
    doctor_id = await _doctor(admin_client, specialty_id)

    response = await admin_client.patch(
        f"/doctors/{doctor_id}",
        json={"last_name": "Wilson", "registration_num": 2000, "specialty_id": new_specialty_id},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["last_name"] == "Wilson"
    assert data["registration_num"] == 2000
    assert data["specialty_id"] == new_specialty_id


@pytest.mark.asyncio
async def test_update_doctor_rejects_taken_registration(admin_client: AsyncClient):
    specialty_id = await _specialty(admin_client)
    await _doctor(admin_client, specialty_id, registration_num=1000)
    other_id = await _doctor(admin_client, specialty_id, registration_num=2000)

    response = await admin_client.patch(
        f"/doctors/{other_id}", json={"registration_num": 1000}
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Ya existe un médico con esa matrícula"


@pytest.mark.asyncio
async def test_update_doctor_rejects_unknown_specialty(admin_client: AsyncClient):
    doctor_id = await _doctor(admin_client, await _specialty(admin_client))
    response = await admin_client.patch(
        f"/doctors/{doctor_id}", json={"specialty_id": 9999}
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "La especialidad indicada no existe"


@pytest.mark.asyncio
async def test_update_and_delete_doctor_not_found(admin_client: AsyncClient):
    assert (
        await admin_client.patch("/doctors/9999", json={"last_name": "Nadie"})
    ).status_code == 404
    assert (await admin_client.delete("/doctors/9999")).status_code == 404


# ----- Users -----

@pytest.mark.asyncio
async def test_update_user(admin_client: AsyncClient):
    user_id = await _patient(admin_client)
    response = await admin_client.patch(
        f"/users/{user_id}", json={"first_name": "Renombrado", "email": "nuevo@test.com"}
    )
    assert response.status_code == 200
    assert response.json()["first_name"] == "Renombrado"
    assert response.json()["email"] == "nuevo@test.com"


@pytest.mark.asyncio
async def test_update_user_rejects_taken_email(admin_client: AsyncClient):
    await _patient(admin_client, "uno@test.com")
    other_id = await _patient(admin_client, "dos@test.com")
    response = await admin_client.patch(
        f"/users/{other_id}", json={"email": "uno@test.com"}
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_update_user_not_found(admin_client: AsyncClient):
    response = await admin_client.patch("/users/9999", json={"first_name": "Nadie"})
    assert response.status_code == 404


# ----- Appointments -----

async def _appointment(client: AsyncClient, hour: str = "09:00:00", days: int = 3) -> dict:
    specialty_id = await _specialty(client, f"Esp-{hour}-{days}")
    doctor_id = await _doctor(client, specialty_id, registration_num=int(hour[:2]) * 100 + days)
    patient_id = await _patient(client, f"p{hour[:2]}{days}@test.com")
    response = await client.post(
        "/appointments/",
        json={
            "appointment_date": _in_days(days),
            "appointment_time": hour,
            "patient_id": patient_id,
            "doctor_id": doctor_id,
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest.mark.asyncio
async def test_update_appointment_reschedules(admin_client: AsyncClient):
    appointment = await _appointment(admin_client)
    response = await admin_client.patch(
        f"/appointments/{appointment['id']}",
        json={"appointment_date": _in_days(7), "appointment_time": "11:30:00"},
    )
    assert response.status_code == 200
    assert response.json()["appointment_date"] == _in_days(7)
    assert response.json()["appointment_time"] == "11:30:00"


@pytest.mark.asyncio
async def test_update_appointment_rejects_past_date(admin_client: AsyncClient):
    appointment = await _appointment(admin_client)
    response = await admin_client.patch(
        f"/appointments/{appointment['id']}", json={"appointment_date": _in_days(-1)}
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "No se pueden registrar turnos en fechas que ya pasaron"


@pytest.mark.asyncio
async def test_update_appointment_rejects_doctor_conflict(admin_client: AsyncClient):
    first = await _appointment(admin_client, hour="09:00:00", days=3)
    # Otro turno con el mismo médico en otro horario: moverlo al horario del primero choca.
    second = await admin_client.post(
        "/appointments/",
        json={
            "appointment_date": first["appointment_date"],
            "appointment_time": "10:00:00",
            "patient_id": first["patient_id"],
            "doctor_id": first["doctor_id"],
        },
    )
    assert second.status_code == 201

    response = await admin_client.patch(
        f"/appointments/{second.json()['id']}", json={"appointment_time": "09:00:00"}
    )
    assert response.status_code == 400
    assert "ya tiene un turno" in response.json()["detail"]


@pytest.mark.asyncio
async def test_update_and_delete_appointment_not_found(admin_client: AsyncClient):
    assert (
        await admin_client.patch("/appointments/9999", json={"appointment_time": "08:00:00"})
    ).status_code == 404
    assert (await admin_client.delete("/appointments/9999")).status_code == 404


@pytest.mark.asyncio
async def test_create_appointment_rejects_past_date_and_unknown_people(
    admin_client: AsyncClient,
):
    specialty_id = await _specialty(admin_client)
    doctor_id = await _doctor(admin_client, specialty_id)
    patient_id = await _patient(admin_client)

    past = await admin_client.post(
        "/appointments/",
        json={
            "appointment_date": _in_days(-1),
            "appointment_time": "09:00:00",
            "patient_id": patient_id,
            "doctor_id": doctor_id,
        },
    )
    assert past.status_code == 400

    unknown_patient = await admin_client.post(
        "/appointments/",
        json={
            "appointment_date": _in_days(2),
            "appointment_time": "09:00:00",
            "patient_id": 9999,
            "doctor_id": doctor_id,
        },
    )
    assert unknown_patient.status_code == 400
    assert unknown_patient.json()["detail"] == "Paciente no encontrado"

    unknown_doctor = await admin_client.post(
        "/appointments/",
        json={
            "appointment_date": _in_days(2),
            "appointment_time": "09:00:00",
            "patient_id": patient_id,
            "doctor_id": 9999,
        },
    )
    assert unknown_doctor.status_code == 400
    assert unknown_doctor.json()["detail"] == "Médico no encontrado"


@pytest.mark.asyncio
async def test_patient_can_update_only_own_appointment(
    admin_client: AsyncClient, patient_user, patient_headers
):
    specialty_id = await _specialty(admin_client)
    doctor_id = await _doctor(admin_client, specialty_id)
    other_id = await _patient(admin_client)

    def body(patient_id: int, hour: str) -> dict:
        return {
            "appointment_date": _in_days(4),
            "appointment_time": hour,
            "patient_id": patient_id,
            "doctor_id": doctor_id,
        }

    own = (await admin_client.post("/appointments/", json=body(patient_user.id, "09:00:00"))).json()
    foreign = (await admin_client.post("/appointments/", json=body(other_id, "10:00:00"))).json()

    ok = await admin_client.patch(
        f"/appointments/{own['id']}", headers=patient_headers, json={"appointment_time": "12:00:00"}
    )
    assert ok.status_code == 200

    not_mine = await admin_client.patch(
        f"/appointments/{foreign['id']}", headers=patient_headers, json={"appointment_time": "13:00:00"}
    )
    assert not_mine.status_code == 403

    reassign = await admin_client.patch(
        f"/appointments/{own['id']}", headers=patient_headers, json={"patient_id": other_id}
    )
    assert reassign.status_code == 403
