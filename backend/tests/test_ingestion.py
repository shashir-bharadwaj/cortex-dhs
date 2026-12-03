def measurement(bed_code, code, value):
    return {
        "event_type": "measurement",
        "source": {"bed_id": bed_code, "device_type": "monitor"},
        "metric": {"code": code, "value": value},
    }


def test_ingest_merges_metrics_into_latest_snapshot(client, auth_headers, patient, bed):
    response = client.post(
        "/api/v1/ingestion/device-events",
        json={
            "events": [
                measurement(bed.bed_id, "heart_rate", 101),
                measurement(bed.bed_id, "spo2", 93),
            ]
        },
    )

    assert response.status_code == 201, response.text
    assert response.json() == {
        "received": 2,
        "processed": 2,
        "vitals_created": 2,
        "alarms_created": 0,
        "failed": 0,
    }

    # Both readings are stored as history rows...
    vitals = client.get(f"/api/v1/patients/{patient.id}/vitals", headers=auth_headers).json()
    assert sorted(v["hr"] or v["spo2"] for v in vitals) == [93, 101]

    # ...and the latest snapshot carries both metrics (the second event must
    # build on the first one's snapshot within the same batch).
    details = client.get(f"/api/v1/patients/{patient.id}/details", headers=auth_headers)
    assert details.status_code == 200, details.text
    latest = details.json()["overview"]["latestVitals"]
    assert latest["hr"] == 101
    assert latest["spo2"] == 93


def test_ingest_unknown_bed_fails_alone(client, auth_headers, patient, bed):
    response = client.post(
        "/api/v1/ingestion/device-events",
        json={
            "events": [
                measurement("NO-SUCH-BED", "heart_rate", 80),
                measurement(bed.bed_id, "respiratory_rate", 22),
            ]
        },
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["failed"] == 1
    assert body["vitals_created"] == 1


def test_patient_record_still_includes_vitals_history(client, auth_headers, patient, vital):
    # by_id() only loads the vitals history on request; GET /patients/{id}
    # opts in and must keep returning it.
    response = client.get(f"/api/v1/patients/{patient.id}", headers=auth_headers)

    assert response.status_code == 200
    assert [v["id"] for v in response.json()["vitals"]] == [vital.id]
