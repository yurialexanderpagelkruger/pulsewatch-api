import httpx
import respx


def _create(client, headers, name="site", url="https://example.com/health"):
    response = client.post(
        "/targets", json={"name": name, "url": url}, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()


@respx.mock
def test_check_ok(client, auth_headers):
    target = _create(client, auth_headers)
    respx.get("https://example.com/health").mock(
        return_value=httpx.Response(200, text="ok")
    )

    response = client.post(f"/targets/{target['id']}/check", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ok"] is True
    assert body["status_code"] == 200
    assert body["latency_ms"] >= 0

    uptime = client.get(f"/targets/{target['id']}/uptime", headers=auth_headers).json()
    assert uptime["checks"] == 1
    assert uptime["ok_count"] == 1
    assert uptime["uptime_percentage"] == 100.0


@respx.mock
def test_check_failure_is_recorded(client, auth_headers):
    target = _create(client, auth_headers, name="broken", url="https://example.com/broken")
    respx.get("https://example.com/broken").mock(
        return_value=httpx.Response(500, text="boom")
    )

    body = client.post(f"/targets/{target['id']}/check", headers=auth_headers).json()
    assert body["ok"] is False
    assert body["status_code"] == 500
    assert "unexpected status 500" in body["error"]

    uptime = client.get(f"/targets/{target['id']}/uptime", headers=auth_headers).json()
    assert uptime["checks"] == 1
    assert uptime["uptime_percentage"] == 0.0


@respx.mock
def test_network_error_is_recorded(client, auth_headers):
    target = _create(client, auth_headers, name="offline", url="https://offline.test/")
    respx.get("https://offline.test/").mock(side_effect=httpx.ConnectError("refused"))

    body = client.post(f"/targets/{target['id']}/check", headers=auth_headers).json()
    assert body["ok"] is False
    assert body["status_code"] is None
    assert "ConnectError" in body["error"]


def test_checks_history_and_limit(client, auth_headers):
    target = _create(client, auth_headers, name="hist", url="https://example.com/hist")
    history = client.get(f"/targets/{target['id']}/checks?limit=5", headers=auth_headers)
    assert history.status_code == 200
    assert isinstance(history.json(), list)


def test_metrics_endpoint(client, auth_headers):
    response = client.get("/metrics", headers=auth_headers)
    assert response.status_code == 200
    assert "pulsewatch_checks_total" in response.text
