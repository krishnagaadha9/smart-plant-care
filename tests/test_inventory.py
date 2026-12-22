import json

from backend.config import SEED_FILE
from backend.seed import seed

FIELDS = (
    "id",
    "common_name",
    "typical_min_days",
    "typical_max_days",
    "check_interval_days",
    "moisture_rule",
)


def test_all_17_plants_match_the_seed_file(client):
    records = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    saved = [{name: plant[name] for name in FIELDS} for plant in client.get("/api/plants").json()]
    assert len(saved) == 17
    assert saved == records


def test_nothing_is_assumed_at_the_start(client):
    for plant in client.get("/api/plants").json():
        assert plant["last_event"] is None
        assert plant["next_check_at"] is None
        assert plant["location"] is None
        assert plant["identification_confidence"] == "provisional"


def test_seeding_again_keeps_edits(client):
    client.patch("/api/plants/P04", json={"common_name": "Moonlight", "location": "Balcony"})
    assert seed() == 0
    plant = client.get("/api/plants").json()[3]
    assert (plant["common_name"], plant["location"]) == ("Moonlight", "Balcony")


def test_every_plant_can_be_edited(client):
    for plant in client.get("/api/plants").json():
        changes = {
            "common_name": f"New name {plant['id']}",
            "nickname": "Nick",
            "scientific_name": "Plantus",
            "identification_confidence": "confirmed",
            "location": "Hall",
            "drainage_type": "reservoir",
            "typical_min_days": 6,
            "typical_max_days": 9,
            "check_interval_days": 6,
            "moisture_rule": "Top dry",
            "seasonal_notes": "Less in winter",
        }
        assert client.patch(f"/api/plants/{plant['id']}", json=changes).status_code == 200
        again = next(p for p in client.get("/api/plants").json() if p["id"] == plant["id"])
        assert again == {**plant, **changes, "moist_check_on": again["moist_check_on"]}


def test_bad_edits_are_refused_and_change_nothing(client):
    before = client.get("/api/plants").json()
    for changes in (
        {"common_name": "  "},
        {"common_name": None},
        {"check_interval_days": 0},
        {"typical_min_days": 100},
        {"photo_path": "../../secret"},
        {"identification_confidence": "maybe"},
    ):
        assert client.patch("/api/plants/P01", json=changes).status_code == 422, changes
    assert client.patch("/api/plants/P99", json={"nickname": "x"}).status_code == 404
    assert client.get("/api/plants").json() == before


def test_photo_appears_once_the_crop_is_in_place(client, data_dir):
    assert client.get("/api/plants/P01/photo").status_code == 404
    (data_dir / "photos" / "P01.jpg").write_bytes(b"first plant")
    first, second = client.get("/api/plants").json()[:2]
    assert client.get(first["photo_url"]).content == b"first plant"
    assert second["photo_url"] is None


def test_other_web_addresses_are_refused(client):
    assert client.get("/api/plants", headers={"host": "evil.example"}).status_code == 403
