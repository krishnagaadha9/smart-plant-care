import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from backend import main


@pytest.fixture
def plants(client, clock):
    """All 17 watered on 23 December in India. The ferns P05 and P10 are due on the 24th."""
    for number in range(1, 18):
        water(client, f"P{number:02}", f"first-{number:04}")
    return client


def water(client, plant, request_id):
    record = {"event_type": "watered", "moisture_observation": "ready", "request_id": request_id}
    assert client.post(f"/api/plants/{plant}/events", json=record).status_code == 201


def pending(client):
    return client.get("/api/reminders/pending").json()


def show_alert(client):
    """What a browser tab does when it finds an alert."""
    alert = pending(client)["alert"]
    if alert and client.post(f"/api/reminders/{alert['id']}/claim").json()["claimed"]:
        client.post(f"/api/reminders/{alert['id']}/ack")
        return alert["plants"]


def snooze(client, hours=1, request_id="snooze-0001"):
    return client.post("/api/reminders/snooze", json={"hours": hours, "request_id": request_id})


def test_alert_starts_at_0830_india_time_and_rings_once(plants, clock):
    clock(2026, 12, 24, 2, 59)  # 08:29 in India
    assert pending(plants)["alert"] is None
    clock(2026, 12, 24, 3, 0)
    assert show_alert(plants) == ["Boston fern (sword fern)", "Curly fern"]
    assert show_alert(plants) is None
    clock(2026, 12, 24, 18, 0)
    assert show_alert(plants) is None
    clock(2026, 12, 25, 3, 0)  # still not checked, so overdue
    assert len(show_alert(plants)) == 2


def test_nothing_due_means_no_alert_all_day(plants, clock):
    clock(2026, 12, 23, 3, 0)
    assert pending(plants)["alert"] is None
    # A plant that becomes due later the same day was just handled in the app, so stay quiet.
    record = {"event_type": "baseline_check", "moisture_observation": "ready", "request_id": "ready-0001"}
    plants.post("/api/plants/P01/events", json=record)
    clock(2026, 12, 23, 6, 0)
    assert pending(plants)["alert"] is None


def test_missed_days_leave_one_alert_after_a_restart(plants, clock, data_dir):
    clock(2026, 12, 24, 3, 0)
    assert pending(plants)["alert"]
    clock(2026, 12, 28, 9, 0)
    with TestClient(main.app, base_url="http://localhost", client=("127.0.0.1", 50000)) as restarted:
        assert len(show_alert(restarted)) > 2
        assert show_alert(restarted) is None
    with sqlite3.connect(data_dir / "plants.db") as database:
        rows = database.execute("SELECT local_date, status FROM reminder_batches ORDER BY id").fetchall()
    assert rows == [("2026-12-24", "missed"), ("2026-12-28", "delivered")]


def test_many_tabs_show_one_alert_and_a_lost_claim_is_retried(plants, clock):
    clock(2026, 12, 24, 3, 0)
    alert = pending(plants)["alert"]
    claim = lambda _=None: plants.post(f"/api/reminders/{alert['id']}/claim").json()["claimed"]
    with ThreadPoolExecutor(8) as tabs:
        assert sum(tabs.map(claim, range(8))) == 1
    assert pending(plants)["alert"] is None
    clock(2026, 12, 24, 3, 1)  # the tab never confirmed
    assert show_alert(plants)
    assert claim() is False


def test_checked_and_archived_plants_leave_the_alert(plants, clock):
    clock(2026, 12, 24, 3, 0)
    assert len(pending(plants)["alert"]["plants"]) == 2
    water(plants, "P05", "second-0001")
    assert pending(plants)["alert"]["plants"] == ["Curly fern"]
    plants.patch("/api/plants/P10", json={"archived": True})
    assert pending(plants)["alert"] is None


def test_snooze_rings_later_without_touching_the_plants(plants, clock):
    clock(2026, 12, 24, 3, 10)
    before = plants.get("/api/plants").json()
    assert show_alert(plants)
    assert snooze(plants, 2).json()["snoozed_until"] == "2026-12-24T05:10:00Z"
    assert snooze(plants, 2).json()["snoozed_until"] == "2026-12-24T05:10:00Z"
    assert plants.get("/api/plants").json() == before
    clock(2026, 12, 24, 5, 9)
    assert show_alert(plants) is None
    clock(2026, 12, 24, 5, 10)
    assert len(show_alert(plants)) == 2
    assert show_alert(plants) is None


def test_snooze_limits_and_cancel(plants, clock):
    assert snooze(plants).status_code == 422  # nothing is due
    clock(2026, 12, 24, 3, 10)
    assert snooze(plants, 4).status_code == 422
    snooze(plants, 3)
    assert snooze(plants, 1, "snooze-0002").json()["snoozed_until"] == "2026-12-24T04:10:00Z"
    assert plants.delete("/api/reminders/snooze").json()["snoozed_until"] is None
    clock(2026, 12, 24, 9, 0)
    assert show_alert(plants) is None


def test_reminder_time_can_be_moved_and_rings_again_today(plants, clock):
    clock(2026, 12, 24, 3, 0)
    assert show_alert(plants)
    settings = plants.put("/api/settings", json={"reminder_time": "09:00"}).json()
    assert (settings["reminder_time"], settings["timezone"]) == ("09:00", "Asia/Kolkata")
    assert show_alert(plants) is None
    clock(2026, 12, 24, 3, 30)
    assert show_alert(plants)
    plants.put("/api/settings", json={"reminder_time": "08:30"})
    assert show_alert(plants) is None
    assert plants.put("/api/settings", json={"reminder_time": "25:00"}).status_code == 422
