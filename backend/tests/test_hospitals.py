def test_list_get_and_list_hospital_units(client, auth_headers, hospital):
    list_response = client.get("/api/v1/hospitals", headers=auth_headers)
    assert list_response.status_code == 200
    assert list_response.json() == [{"id": hospital.id, "name": hospital.name}]

    get_response = client.get(f"/api/v1/hospitals/{hospital.id}", headers=auth_headers)
    assert get_response.status_code == 200
    assert get_response.json()["name"] == hospital.name
    assert get_response.json()["code"] == hospital.code

    units_response = client.get(f"/api/v1/hospitals/{hospital.id}/units", headers=auth_headers)
    assert units_response.status_code == 200
    assert [unit["name"] for unit in units_response.json()["units"]] == ["MICU"]


def test_get_hospital_not_found(client, auth_headers):
    response = client.get("/api/v1/hospitals/9999", headers=auth_headers)

    assert response.status_code == 404
