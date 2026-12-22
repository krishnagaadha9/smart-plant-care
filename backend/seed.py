"""Add the starting plants. Safe to rerun: existing plants are never changed."""

import json

from sqlalchemy.orm import Session

from backend.config import SEED_FILE
from backend.database import prepare_database
from backend.models import Plant


def seed() -> int:
    engine = prepare_database()
    records = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    added = 0
    with Session(engine) as session, session.begin():
        for record in records:
            if session.get(Plant, record["id"]) is None:
                session.add(
                    Plant(
                        **record,
                        identification_confidence="provisional",
                        drainage_type="unknown",
                        photo_path=f"{record['id']}.jpg",
                    )
                )
                added += 1
    engine.dispose()
    return added


if __name__ == "__main__":
    print(f"Added {seed()} plants. Existing plants were left as they were.")
