def alarm_payload(patient, bed, device, severity="Warning"):
    return {
        "patientId": patient.id,
        "patientName": patient.name,
        "bedId": bed.bed_id,
        "device": device.device_type,
        "message": "Heart rate warning",
        "severity": severity,
    }


def test_create_list_and_patient_alarm_filter(client, auth_headers, patient, bed, device):
    response = client.post("/api/v1/alarms", headers=auth_headers, json=alarm_payload(patient, bed, device))

    assert response.status_code == 201
    alarm_id = response.json()["id"]

    list_response = client.get("/api/v1/alarms", headers=auth_headers, params={"severity": "Warning"})
    assert list_response.status_code == 200
    assert any(item["id"] == alarm_id for item in list_response.json())

    patient_response = client.get(f"/api/v1/patients/{patient.id}/alarms", headers=auth_headers)
    assert patient_response.status_code == 200
    assert any(item["id"] == alarm_id for item in patient_response.json())


def test_acknowledge_silence_and_escalate_alarm(client, auth_headers, alarm):
    ack_response = client.patch(
        f"/api/v1/alarms/{alarm.id}/acknowledge",
        headers=auth_headers,
        json={"acknowledgedBy": "nurse"},
    )
    assert ack_response.status_code == 200
    assert ack_response.json()["acknowledged"] is True

    silence_response = client.patch(
        f"/api/v1/alarms/{alarm.id}/silence",
        headers=auth_headers,
        json={"silencedBy": "nurse", "durationMinutes": 5},
    )
    assert silence_response.status_code == 200
    assert silence_response.json()["silenced"] is True

    escalate_response = client.patch(
        f"/api/v1/alarms/{alarm.id}/escalate",
        headers=auth_headers,
        json={"escalatedBy": "nurse", "escalateTo": "doctor"},
    )
    assert escalate_response.status_code == 200
    assert escalate_response.json()["escalated"] is True


def test_silence_alarm_rejects_non_positive_duration(client, auth_headers, alarm):
    response = client.patch(
        f"/api/v1/alarms/{alarm.id}/silence",
        headers=auth_headers,
        json={"silencedBy": "nurse", "durationMinutes": 0},
    )

    assert response.status_code == 400


def test_patient_alarms_filter_by_acknowledged(client, auth_headers, patient, alarm):
    url = f"/api/v1/patients/{patient.id}/alarms"

    unacked = client.get(url, headers=auth_headers, params={"acknowledged": "false"})
    assert unacked.status_code == 200
    assert [item["id"] for item in unacked.json()] == [alarm.id]

    client.patch(
        f"/api/v1/alarms/{alarm.id}/acknowledge",
        headers=auth_headers,
        json={"acknowledgedBy": "nurse"},
    )

    assert client.get(url, headers=auth_headers, params={"acknowledged": "false"}).json() == []
    acked = client.get(url, headers=auth_headers, params={"acknowledged": "true"}).json()
    assert [item["id"] for item in acked] == [alarm.id]
