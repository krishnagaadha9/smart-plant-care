from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import main
from backend.models import CareEvent


def check(client, plant="P01", request_id="request-0001", **details):
    body = {"event_type": "baseline_check", "request_id": request_id, **details}
    return client.post(f"/api/plants/{plant}/events", json=body)


def event_count():
    with Session(main.app.state.engine) as session:
        return session.scalar(select(func.count()).select_from(CareEvent))


@pytest.mark.parametrize(
    "plant_id, days", [("P05", 1), ("P15", 1), ("P02", 2), ("P16", 2), ("P01", 3), ("P09", 4)]
)
def test_moist_soil_waits_a_quarter_of_the_check_interval(client, clock, plant_id, days):
    plant = client.get("/api/plants").json()[int(plant_id[1:]) - 1]
    assert plant["moist_check_on"] == f"2026-12-{23 + days}"
    plant = check(client, plant_id, moisture_observation="moist").json()
    assert plant["next_check_at"] == f"2026-12-{23 + days}T03:00:00Z"


def test_moist_soil_date_follows_the_india_calendar(client, clock):
    plant = check(client, "P05", moisture_observation="moist").json()
    # 08:30 on 24 December in India
    assert plant["next_check_at"] == "2026-12-24T03:00:00Z"
    assert plant["days_until_check"] == 1
    assert plant["last_event"]["moisture_observation"] == "moist"


def test_moist_date_can_be_changed_within_limits(client, clock):
    today = date(2026, 12, 23)
    for days, code in ((0, 422), (91, 422), (90, 201)):
        chosen = (today + timedelta(days=days)).isoformat()
        assert check(client, moisture_observation="moist", next_check_on=chosen).status_code == code
    assert event_count() == 1


@pytest.mark.parametrize("hour", [1, 12])
def test_ready_soil_is_due_now_and_is_not_called_watered(client, clock, hour):
    clock(2026, 12, 23, hour, 0)
    plant = check(client, moisture_observation="ready").json()
    assert plant["days_until_check"] == 0
    with Session(main.app.state.engine) as session:
        assert [event.event_type for event in session.scalars(select(CareEvent))] == ["baseline_check"]


def test_same_request_is_saved_once(client, clock):
    first = check(client, moisture_observation="moist", notes="Damp")
    again = check(client, moisture_observation="moist", notes="Damp")
    assert again.json() == first.json()
    assert event_count() == 1
    assert check(client, plant="P02", moisture_observation="moist").status_code == 409


def test_all_17_checks_survive_a_restart(client):
    for number in range(1, 18):
        reply = check(client, f"P{number:02}", f"request-{number:04}", moisture_observation="moist")
        assert reply.status_code == 201
    before = client.get("/api/plants").json()
    with TestClient(main.app, base_url="http://localhost", client=("127.0.0.1", 50000)) as restarted:
        assert restarted.get("/api/plants").json() == before
    assert all(plant["last_event"] for plant in before)


def test_snooze_waits_for_phase_3(client):
    body = {"event_type": "snoozed", "request_id": "request-0001", "moisture_observation": "ready"}
    assert client.post("/api/plants/P01/events", json=body).status_code == 422
