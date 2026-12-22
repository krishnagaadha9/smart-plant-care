import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from backend import access, main
from backend.announce import Announcer

PIN = "482913"
HOME_NAME = "http://plant-mac.local:8000"


def device(client, host=HOME_NAME, address="192.168.1.20"):
    """Another device. It shares the running app with the client of the computer itself."""
    return TestClient(main.app, base_url=host, client=(address, 50000))


@pytest.fixture
def phone(client):
    assert client.put("/api/access", json={"pin": PIN}).status_code == 200
    return device(client)


def sign_in(phone, pin=PIN):
    return phone.post("/api/access/sign-in", json={"pin": pin})


def test_closed_to_other_devices_at_first(client):
    phone = device(client)
    assert phone.get("/api/access").json() == {
        "this_computer": False,
        "wifi_access": "closed",
        "signed_in": False,
        "addresses": [],
    }
    assert phone.get("/api/plants").status_code == 401
    assert sign_in(phone).status_code == 403
    assert client.get("/api/plants").status_code == 200


def test_nothing_private_opens_without_the_pin(phone):
    """Checks every address the app has, so a new one cannot be forgotten."""
    open_to_all = {"/api/health", "/api/access", "/api/access/sign-in"}
    checked = 0
    for path, methods in main.app.openapi()["paths"].items():
        for method in methods:
            if path in open_to_all and method in {"get", "post"}:
                continue
            address = path.format(plant_id="P01", event_id=1, batch_id=1)
            assert phone.request(method, address, json={}).status_code in {401, 403}, (method, path)
            checked += 1
    assert checked >= 16


def test_the_pin_opens_plants_but_not_settings_or_alerts(phone, client):
    assert sign_in(phone, "000000").status_code == 403
    assert phone.get("/api/plants").status_code == 401
    assert sign_in(phone).status_code == 200
    assert len(phone.get("/api/plants").json()) == 17
    record = {"event_type": "watered", "moisture_observation": "ready", "request_id": "phone-0001"}
    assert phone.post("/api/plants/P01/events", json=record).status_code == 201
    assert client.get("/api/plants").json()[0]["last_event"]["event_type"] == "watered"

    assert phone.put("/api/settings", json={"notifications_enabled": False}).status_code == 403
    assert phone.post("/api/reminders/1/claim").status_code == 403
    assert phone.put("/api/access", json={"pin": "111111"}).status_code == 403


def test_a_new_pin_or_closing_signs_devices_out(phone, client):
    sign_in(phone)
    client.put("/api/access", json={"pin": "735190"})
    assert phone.get("/api/plants").status_code == 401
    assert sign_in(phone).status_code == 403
    assert sign_in(phone, "735190").status_code == 200
    client.delete("/api/access")
    assert phone.get("/api/plants").status_code == 401


def test_the_pin_can_be_left_out(phone, client):
    assert phone.put("/api/access", json={"pin": None}).status_code == 403
    assert client.put("/api/access", json={}).status_code == 422
    assert client.put("/api/access", json={"pin": None}).json()["wifi_access"] == "open"
    assert phone.get("/api/plants").status_code == 200
    assert phone.put("/api/settings", json={"notifications_enabled": False}).status_code == 403
    assert device(client, address="8.8.8.8").get("/api/plants").status_code == 403
    client.put("/api/access", json={"pin": PIN})
    assert phone.get("/api/plants").status_code == 401


def test_guessing_is_paused(phone, client, clock):
    clock(2026, 12, 24, 10, 0)
    for _ in range(5):
        assert sign_in(phone, "000000").status_code == 403
    assert sign_in(phone).status_code == 429
    assert sign_in(device(client, address="192.168.1.21")).status_code == 429
    clock(2026, 12, 24, 10, 5)
    assert sign_in(phone).status_code == 200


def test_other_websites_cannot_use_a_signed_in_phone(phone):
    sign_in(phone)
    record = {"event_type": "watered", "moisture_observation": "ready", "request_id": "other-0001"}
    for origin, expected in [("http://evil.example", 403), ("null", 403), (HOME_NAME, 201)]:
        answer = phone.post("/api/plants/P02/events", json=record, headers={"origin": origin})
        assert answer.status_code == expected


def test_only_home_addresses_are_answered(client):
    assert device(client, address="8.8.8.8").get("/api/access").status_code == 403
    assert device(client, host="http://evil.example").get("/api/access").status_code == 403
    assert device(client, host="http://192.168.1.5:8000").get("/api/access").status_code == 200
    # A device cannot pass as this computer by the name it asks for, or the other way round.
    assert not device(client, host="http://localhost").get("/api/access").json()["this_computer"]
    own = device(client, address="127.0.0.1")
    assert not own.get("/api/access").json()["this_computer"]


def test_the_computer_is_told_where_to_find_the_app(client, monkeypatch):
    monkeypatch.setattr(access, "network_name", lambda: "plant-mac.local")
    monkeypatch.setattr(access, "network_number", lambda: None)
    monkeypatch.setattr(access.sys, "platform", "linux")
    assert client.get("/api/access").json()["addresses"] == ["http://plant-mac.local:80"]
    # A Mac that is not announcing itself cannot be found by name.
    monkeypatch.setattr(access.sys, "platform", "darwin")
    assert client.get("/api/access").json()["addresses"] == []


def test_the_name_is_announced_only_while_open(client, monkeypatch):
    command = [sys.executable, "-c", "import time; time.sleep(60)"]
    monkeypatch.setattr(Announcer, "start", lambda self: subprocess.Popen(command))
    announcer = main.app.state.announcer
    client.put("/api/access", json={"pin": None})
    first = announcer.process
    announcer.update(True)
    assert announcer.running and announcer.process is first
    first.kill()
    first.wait()
    announcer.update(True)  # what the scheduler does every 30 seconds
    assert announcer.running and announcer.process is not first
    client.delete("/api/access")
    assert not announcer.running


def test_two_people_cannot_record_the_same_check(client):
    def water(request_id, seen):
        record = {"event_type": "watered", "moisture_observation": "ready", "request_id": request_id}
        return client.post("/api/plants/P05/events", json={**record, "seen_event_id": seen})

    first = water("first-0001", None)
    assert first.status_code == 201
    assert "another device" in water("second-0001", None).json()["detail"]
    assert water("first-0001", None).status_code == 201  # the same click sent again
    assert water("third-0001", first.json()["last_event"]["id"]).status_code == 201
