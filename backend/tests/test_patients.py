def patient_payload(hospital, bed=None, name="Created Patient", cr_number="CR-NEW-001"):
    return {
        "mrn": "MRN-NEW-001",
        "crNumber": cr_number,
        "name": name,
        "age": 50,
        "gender": "MALE",
        "bedId": bed.id if bed else None,
        "diagnosis": "Sepsis",
        "weight": 72.5,
        "height": 171.0,
        "bloodGroup": "O+",
        "doctor": "Dr Test",
        "hospitalId": hospital.id,
        "history": ["Admitted"],
        "comorbidities": ["Diabetes"],
    }


def test_create_patient(client, auth_headers, hospital, bed):
    response = client.post(
        "/api/v1/patients",
        headers=auth_headers,
        json=patient_payload(hospital, bed),
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Created Patient"
    assert response.json()["bedId"] == bed.id


def test_create_patient_validates_required_name(client, auth_headers, hospital):
    payload = patient_payload(hospital)
    payload.pop("name")

    response = client.post("/api/v1/patients", headers=auth_headers, json=payload)

    assert response.status_code == 422


def test_list_and_get_patient(client, auth_headers, patient, vital, timeline_event):
    list_response = client.get("/api/v1/patients", headers=auth_headers)
    assert list_response.status_code == 200
    assert any(item["id"] == patient.id for item in list_response.json())

    detail_response = client.get(f"/api/v1/patients/{patient.id}", headers=auth_headers)
    assert detail_response.status_code == 200
    body = detail_response.json()
    assert body["name"] == patient.name
    # GET /patients/{id} still returns the vitals history and timeline.
    assert body["vitals"]
    assert body["timeline"]


def test_get_patient_not_found(client, auth_headers):
    response = client.get("/api/v1/patients/9999", headers=auth_headers)

    assert response.status_code == 404


def test_update_and_discharge_patient(client, auth_headers, hospital, patient):
    response = client.put(
        f"/api/v1/patients/{patient.id}",
        headers=auth_headers,
        json=patient_payload(hospital, name="Updated Patient", cr_number=patient.cr_number),
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Patient"

    discharge_response = client.post(
        f"/api/v1/patients/{patient.id}/discharge",
        headers=auth_headers,
    )

    assert discharge_response.status_code == 200
    assert discharge_response.json()["status"] == "discharged"
