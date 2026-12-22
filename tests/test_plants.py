from io import BytesIO

from PIL import Image

NEW = {
    "common_name": "Money plant",
    "typical_min_days": 5,
    "typical_max_days": 8,
    "check_interval_days": 4,
    "moisture_rule": "Top 2 cm dry",
}


def picture(kind="JPEG", size=(40, 60), **options):
    data = BytesIO()
    Image.new("RGB", size, "green").save(data, kind, **options)
    return data.getvalue()


def upload(client, data, plant="P01"):
    return client.post(f"/api/plants/{plant}/photo", content=data)


def test_new_plant_needs_a_first_check(client):
    plant = client.post("/api/plants", json=NEW).json()
    assert (plant["id"], plant["photo_url"], plant["next_check_at"]) == ("P18", None, None)
    assert client.get("/api/today").json()["first_check"][-1] == plant
    assert client.post("/api/plants", json={**NEW, "typical_max_days": 2}).status_code == 422
    assert client.post("/api/plants", json={"common_name": "Only a name"}).status_code == 422
    assert len(client.get("/api/plants").json()) == 18


def test_archive_hides_a_plant_and_restore_brings_it_back(client):
    before = client.get("/api/plants").json()[0]
    assert client.patch("/api/plants/P01", json={"archived": True}).json()["archived_at"]
    assert "P01" not in [plant["id"] for plant in client.get("/api/today").json()["first_check"]]
    record = {"event_type": "watered", "moisture_observation": "ready", "request_id": "request-0001"}
    assert client.post("/api/plants/P01/events", json=record).status_code == 404
    assert client.patch("/api/plants/P01", json={"archived": False}).json() == before


def test_an_archived_number_is_not_used_again(client):
    client.patch("/api/plants/P17", json={"archived": True})
    assert client.post("/api/plants", json=NEW).json()["id"] == "P18"


def test_replacing_a_photo_keeps_the_old_file_and_the_records(client, data_dir):
    old = data_dir / "photos" / "P01.jpg"
    old.write_bytes(picture())
    before = client.get("/api/plants").json()[0]
    for kind in ("JPEG", "PNG", "WEBP"):
        after = upload(client, picture(kind, size=(3000, 2000))).json()
        assert after["photo_url"] != before["photo_url"]
        assert {**after, "photo_url": None} == {**before, "photo_url": None}
        with Image.open(BytesIO(client.get(after["photo_url"]).content)) as saved:
            assert (saved.format, saved.size) == ("JPEG", (1600, 1067))
    assert old.read_bytes() == picture()


def test_phone_photos_are_turned_upright(client):
    turned = Image.Exif()
    turned[0x0112] = 6
    url = upload(client, picture(size=(60, 40), exif=turned)).json()["photo_url"]
    with Image.open(BytesIO(client.get(url).content)) as saved:
        assert saved.size == (40, 60)
        assert not saved.getexif()


def test_bad_photos_are_refused_and_nothing_is_saved(client, data_dir, monkeypatch):
    for data in (b"", b"<svg></svg>", picture("GIF"), picture(size=(900, 900))[:-400]):
        assert upload(client, data).status_code == 422
    monkeypatch.setattr("backend.main.MAX_UPLOAD_BYTES", 100)
    assert upload(client, picture()).status_code == 413
    assert upload(client, b"", "P99").status_code == 404
    assert list((data_dir / "photos").iterdir()) == []
