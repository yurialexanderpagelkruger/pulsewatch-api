def test_health_is_public(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["targets"] == 0


def test_requires_api_key(client):
    assert client.get("/targets").status_code == 401
    assert client.get("/targets", headers={"X-API-Key": "wrong"}).status_code == 401


def test_create_and_list_targets(client, auth_headers):
    payload = {
        "name": "example",
        "url": "https://example.com/health",
        "interval_seconds": 30,
        "expected_status": 200,
    }
    created = client.post("/targets", json=payload, headers=auth_headers)
    assert created.status_code == 201, created.text
    target = created.json()
    assert target["name"] == "example"
    assert target["enabled"] is True

    listed = client.get("/targets", headers=auth_headers)
    assert listed.status_code == 200
    assert [t["name"] for t in listed.json()] == ["example"]

    fetched = client.get(f"/targets/{target['id']}", headers=auth_headers)
    assert fetched.status_code == 200


def test_duplicate_name_returns_conflict(client, auth_headers):
    payload = {"name": "dup", "url": "https://example.com"}
    assert client.post("/targets", json=payload, headers=auth_headers).status_code == 201
    assert client.post("/targets", json=payload, headers=auth_headers).status_code == 409


def test_update_and_delete(client, auth_headers):
    created = client.post(
        "/targets", json={"name": "tmp", "url": "https://example.com"}, headers=auth_headers
    ).json()
    patched = client.patch(
        f"/targets/{created['id']}", json={"enabled": False}, headers=auth_headers
    )
    assert patched.status_code == 200
    assert patched.json()["enabled"] is False

    deleted = client.delete(f"/targets/{created['id']}", headers=auth_headers)
    assert deleted.status_code == 204
    assert client.get(f"/targets/{created['id']}", headers=auth_headers).status_code == 404


def test_validation_rejects_bad_url(client, auth_headers):
    response = client.post(
        "/targets", json={"name": "bad", "url": "not-a-url"}, headers=auth_headers
    )
    assert response.status_code == 422
