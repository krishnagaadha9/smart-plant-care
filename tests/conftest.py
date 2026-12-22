from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("PLANT_DATA_DIR", str(tmp_path))
    return tmp_path


@pytest.fixture(autouse=True)
def no_background_jobs(monkeypatch):
    """Tests move the clock themselves, so nothing may run on real time or reach the network."""
    idle = SimpleNamespace(shutdown=lambda: None)
    monkeypatch.setattr("backend.main.start_scheduler", lambda engine, announcer: idle)
    monkeypatch.setattr("backend.announce.Announcer.start", lambda self: None)


@pytest.fixture
def client(data_dir):
    from backend.main import app
    from backend.seed import seed

    seed()
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 50000)) as client:
        yield client


@pytest.fixture
def clock(monkeypatch):
    from backend import care, main

    def set_time(*parts):
        for module in (care, main):
            monkeypatch.setattr(module, "utc_now", lambda: datetime(*parts, tzinfo=timezone.utc))

    # 01:00 on 23 December in India, still 22 December in UTC
    set_time(2026, 12, 22, 19, 30)
    return set_time
