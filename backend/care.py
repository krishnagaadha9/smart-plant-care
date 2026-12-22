"""Recording care, undoing it, and sorting plants for the Today page."""

from datetime import timedelta
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import photos_dir
from backend.models import CareEvent, Plant
from backend.schedule import check_time_on, local_date, moist_check_day, utc_now
from backend.schemas import CareRecord, EventOut, PlantOut, TodayOut

LONGEST_WAIT_DAYS = 90


class NotAllowed(ValueError):
    pass


def latest_event(session: Session, plant_id: str) -> CareEvent | None:
    """The newest record that has not been undone."""
    return session.scalar(
        select(CareEvent)
        .where(CareEvent.plant_id == plant_id, CareEvent.undone_at.is_(None))
        .order_by(CareEvent.id.desc())
        .limit(1)
    )


def last_watering(session: Session, plant_id: str) -> CareEvent | None:
    return session.scalar(
        select(CareEvent)
        .where(
            CareEvent.plant_id == plant_id,
            CareEvent.event_type == "watered",
            CareEvent.undone_at.is_(None),
        )
        .order_by(CareEvent.occurred_at.desc())
        .limit(1)
    )


def photo_file(plant: Plant) -> Path | None:
    if not plant.photo_path:
        return None
    path = photos_dir() / Path(plant.photo_path).name
    return path if path.is_file() else None


def describe(session: Session, plant: Plant) -> PlantOut:
    today = local_date(utc_now())
    photo = photo_file(plant)
    event = latest_event(session, plant.id)
    watering = last_watering(session, plant.id)
    worked_out = {
        # The file time in the address makes the browser reload a replaced photo.
        "photo_url": f"/api/plants/{plant.id}/photo?v={photo.stat().st_mtime_ns}" if photo else None,
        "days_until_check": (local_date(plant.next_check_at) - today).days
        if plant.next_check_at
        else None,
        "moist_check_on": moist_check_day(plant.check_interval_days, plant.next_check_at, today),
        "last_watered_at": watering.occurred_at if watering else None,
        "last_event": EventOut.model_validate(event) if event else None,
    }
    stored = {name: getattr(plant, name) for name in PlantOut.model_fields if name not in worked_out}
    return PlantOut(**stored, **worked_out)


def today_view(session: Session) -> TodayOut:
    today = local_date(utc_now())
    view = TodayOut(
        today=today, first_check=[], overdue=[], due_today=[], upcoming=[], completed_today=[]
    )
    active = select(Plant).where(Plant.archived_at.is_(None)).order_by(Plant.next_check_at, Plant.id)
    for plant in session.scalars(active):
        item = describe(session, plant)
        if item.days_until_check is None:
            view.first_check.append(item)
        elif item.days_until_check < 0:
            view.overdue.append(item)
        elif item.days_until_check == 0:
            view.due_today.append(item)
        elif item.last_event and local_date(item.last_event.occurred_at) == today:
            view.completed_today.append(item)
        else:
            view.upcoming.append(item)
    return view


def add_event(session: Session, plant: Plant, record: CareRecord) -> None:
    """Add the record and move the next check together. The caller commits both or neither."""
    now = utc_now()
    today = local_date(now)
    occurred_at = now

    if "seen_event_id" in record.model_fields_set:
        latest = latest_event(session, plant.id)
        if record.seen_event_id != (latest.id if latest else None):
            raise NotAllowed(
                "This plant was recorded on another device or tab in the meantime. "
                "Nothing was saved. Close this form to see the new record."
            )

    if record.event_type == "watered":
        day = record.watered_on or today
        latest = latest_event(session, plant.id)
        if day > today:
            raise NotAllowed("The watering date cannot be in the future")
        if latest and day < local_date(latest.occurred_at):
            raise NotAllowed("The watering date cannot be before this plant's last record")
        if day < today - timedelta(days=LONGEST_WAIT_DAYS):
            raise NotAllowed(f"Choose a watering date within the last {LONGEST_WAIT_DAYS} days")
        if day < today:
            # Only the date is known for an earlier watering, so use the usual check time.
            occurred_at = check_time_on(day)
        next_check_at = check_time_on(day + timedelta(days=plant.check_interval_days))
    elif record.moisture_observation == "ready":
        next_check_at = min(now, check_time_on(today))
    else:
        day = record.next_check_on or moist_check_day(
            plant.check_interval_days, plant.next_check_at, today
        )
        if not today < day <= today + timedelta(days=LONGEST_WAIT_DAYS):
            raise NotAllowed(
                f"Choose a next check from tomorrow up to {LONGEST_WAIT_DAYS} days ahead"
            )
        next_check_at = check_time_on(day)

    session.add(
        CareEvent(
            plant_id=plant.id,
            event_type=record.event_type,
            occurred_at=occurred_at,
            moisture_observation=record.moisture_observation,
            volume_ml=record.volume_ml,
            notes=record.notes or None,
            previous_next_check_at=plant.next_check_at,
            request_id=record.request_id,
        )
    )
    plant.next_check_at = next_check_at


def undo_event(session: Session, plant: Plant, event: CareEvent) -> None:
    """Put the earlier check date back. The record is marked, not deleted."""
    if event.undone_at is not None:
        return
    if latest_event(session, plant.id).id != event.id:
        raise NotAllowed("Only the plant's last record can be undone")
    event.undone_at = utc_now()
    plant.next_check_at = event.previous_next_check_at
