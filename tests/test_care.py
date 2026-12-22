import sqlite3

import pytest
from fastapi.testclient import TestClient

from backend import main


def record(client, plant="P02", request_id="request-0001", **details):
    body = {"event_type": "watered", "moisture_observation": "ready", "request_id": request_id}
    return client.post(f"/api/plants/{plant}/events", json={**body, **details})


def moist(client, plant="P02", request_id="request-0001", **details):
    details = {"event_type": "moist", "moisture_observation": "moist", **details}
    return record(client, plant, request_id, **details)


def undo(client, plant):
    return client.post(f"/api/events/{plant['last_event']['id']}/undo")


def groups(client):
    view = client.get("/api/today").json()
    view.pop("today")
    return {name: [plant["id"] for plant in plants] for name, plants in view.items() if plants}


def test_watering_sets_the_full_interval_from_the_watering_date(client, clock):
    plant = record(client, volume_ml=250, notes="Drained well").json()
    assert plant["next_check_at"] == "2026-12-28T03:00:00Z"
    assert plant["last_watered_at"] == "2026-12-22T19:30:00Z"
    assert plant["last_event"]["volume_ml"] == 250


def test_an_earlier_watering_date_counts_from_that_date(client, clock):
    plant = record(client, watered_on="2026-12-20").json()
    assert plant["next_check_at"] == "2026-12-25T03:00:00Z"
    assert plant["last_watered_at"] == "2026-12-20T03:00:00Z"


def test_impossible_waterings_are_refused(client, clock):
    assert record(client, moisture_observation="moist").status_code == 422
    assert record(client, watered_on="2026-12-24").status_code == 422
    assert record(client, watered_on="2026-09-01").status_code == 422
    assert record(client, volume_ml=0).status_code == 422
    assert record(client, next_check_on="2026-12-30").status_code == 422
    assert moist(client, volume_ml=100).status_code == 422
    assert groups(client) == {"first_check": [f"P{n:02}" for n in range(1, 18)]}
    moist(client)
    assert record(client, request_id="request-0002", watered_on="2026-12-22").status_code == 422


def test_moist_never_changes_last_watered_or_pulls_a_check_forward(client, clock):
    watered = record(client, "P01").json()
    again = moist(client, "P01", "request-0002").json()
    assert again["last_watered_at"] == watered["last_watered_at"]
    assert again["next_check_at"] == watered["next_check_at"]
    # A date the person picks still wins.
    picked = moist(client, "P01", "request-0003", next_check_on="2026-12-24").json()
    assert picked["next_check_at"] == "2026-12-24T03:00:00Z"


def test_today_groups_follow_india_dates(client, clock):
    for number in range(1, 18):
        record(client, f"P{number:02}", f"request-{number:04}")
    assert len(groups(client)["completed_today"]) == 17

    clock(2026, 12, 23, 18, 29)  # 23:59 on 23 December in India
    assert len(groups(client)["completed_today"]) == 17
    clock(2026, 12, 23, 18, 30)  # midnight
    now = groups(client)
    assert now["due_today"] == ["P05", "P10"]
    assert len(now["upcoming"]) == 15 and now["upcoming"][0] == "P15"

    clock(2026, 12, 24, 18, 30)
    now = groups(client)
    assert now["overdue"] == ["P05", "P10"]
    overdue = client.get("/api/today").json()["overdue"][0]
    assert overdue["days_until_check"] == -1

    moist(client, "P05", "request-0100")
    now = groups(client)
    assert (now["overdue"], now["completed_today"]) == (["P10"], ["P05"])


def test_ready_but_not_watered_stays_due(client, clock):
    record(client, "P03", event_type="baseline_check")
    assert groups(client)["due_today"] == ["P03"]


def test_undo_restores_the_schedule_and_survives_a_restart(client, clock):
    first = moist(client).json()
    second = record(client, request_id="request-0002").json()
    assert undo(client, first).status_code == 422
    assert undo(client, second).json() == first
    # Pressing undo twice changes nothing more, and an old retry does not bring the record back.
    assert undo(client, second).json() == first
    assert record(client, request_id="request-0002").json() == first
    with TestClient(main.app, base_url="http://localhost", client=("127.0.0.1", 50000)) as restarted:
        assert restarted.get("/api/plants").json()[1] == first
        assert undo(restarted, first).json()["next_check_at"] is None


def test_same_watering_is_saved_once(client, clock, data_dir):
    first = record(client).json()
    assert record(client).json() == first
    with sqlite3.connect(data_dir / "plants.db") as database:
        assert database.execute("SELECT count(*) FROM care_events").fetchone() == (1,)


@pytest.mark.parametrize("sender, code", [("cross-site", 403), ("same-site", 403), ("same-origin", 200)])
def test_other_websites_cannot_change_records(client, sender, code):
    plant = record(client).json()
    reply = client.post(
        f"/api/events/{plant['last_event']['id']}/undo", headers={"sec-fetch-site": sender}
    )
    assert reply.status_code == code


def test_phase_1_records_survive_the_upgrade(data_dir):
    """Build a Phase 1 database, and open it with this version."""
    from alembic import command
    from alembic.config import Config

    from backend.database import MIGRATIONS, make_engine

    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    engine = make_engine()
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "0001")
        connection.exec_driver_sql(
            "INSERT INTO plants (id, common_name, identification_confidence, photo_path, drainage_type,"
            " typical_min_days, typical_max_days, check_interval_days, moisture_rule, next_check_at)"
            " VALUES ('P02', 'Fig', 'provisional', 'P02.jpg', 'unknown', 7, 10, 5, 'Dry',"
            " '2026-03-27 03:00:00.000000')"
        )
        connection.exec_driver_sql(
            "INSERT INTO care_events (plant_id, event_type, occurred_at, moisture_observation,"
            " previous_next_check_at, request_id) VALUES"
            " ('P02', 'baseline_check', '2026-03-22 10:00:00.000000', 'moist', NULL, 'baseline-1'),"
            " ('P02', 'watered', '2026-03-22 11:00:00.000000', NULL,"
            " '2026-03-24 03:00:00.000000', 'watered-1')"
        )
        before = connection.exec_driver_sql("SELECT * FROM care_events").all()
    engine.dispose()

    with TestClient(main.app, base_url="http://localhost", client=("127.0.0.1", 50000)) as client:
        plant = client.get("/api/plants").json()[0]
        assert plant["last_watered_at"] == "2026-03-22T11:00:00Z"
        assert plant["next_check_at"] == "2026-03-27T03:00:00Z"
        assert plant["last_event"]["event_type"] == "watered"
        with main.app.state.engine.connect() as connection:
            after = connection.exec_driver_sql("SELECT * FROM care_events").all()
        assert [tuple(row) + (None,) for row in before] == [tuple(row) for row in after]
        assert undo(client, plant).json()["next_check_at"] == "2026-03-24T03:00:00Z"
