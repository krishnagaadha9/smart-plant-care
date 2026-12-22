"""Deciding when to alert. Every alert covers all plants due at that moment."""

from datetime import datetime, time, timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from backend.care import NotAllowed
from backend.models import Plant, ReminderBatch, Settings
from backend.schedule import check_time_on, local_date

# A tab that claims an alert but never confirms it loses the claim after this long.
CLAIM_LEASE = timedelta(seconds=60)
OPEN = ("pending", "claimed")


def get_settings(session: Session) -> Settings:
    return session.get_one(Settings, 1)


def reminder_time(settings: Settings) -> time:
    return time.fromisoformat(settings.reminder_time)


def plant_name(plant: Plant) -> str:
    return plant.nickname or plant.common_name


def active_plants(session: Session) -> list[Plant]:
    return list(
        session.scalars(
            select(Plant).where(Plant.archived_at.is_(None)).order_by(Plant.next_check_at, Plant.id)
        )
    )


def due_plants(session: Session, now: datetime) -> list[Plant]:
    """Due today, overdue, or never checked: the plants the Today page asks about."""
    today = local_date(now)
    return [
        plant
        for plant in active_plants(session)
        if plant.next_check_at is None or local_date(plant.next_check_at) <= today
    ]


def close_open_batches(session: Session, status: str, *conditions) -> None:
    session.execute(
        update(ReminderBatch)
        .where(ReminderBatch.status.in_(OPEN), *conditions)
        .values(status=status)
    )


def add_batch(session: Session, key: str, kind: str, due_at: datetime, now: datetime, status: str):
    """Adding the same key twice keeps the first one."""
    session.execute(
        insert(ReminderBatch)
        .values(
            batch_key=key,
            local_date=local_date(due_at),
            kind=kind,
            status=status,
            due_at=due_at,
            created_at=now,
        )
        .on_conflict_do_nothing(index_elements=["batch_key"])
    )


def current_batch(session: Session, now: datetime) -> ReminderBatch | None:
    """Bring the alerts up to date and return the one to show now, if any.

    Safe to call at any time and as often as wanted. After days asleep it leaves one alert, not
    one for each missed day.
    """
    today = local_date(now)
    due = due_plants(session, now)
    close_open_batches(session, "missed", ReminderBatch.local_date < today)

    daily_at = check_time_on(today, reminder_time(get_settings(session)))
    if now >= daily_at:
        add_batch(
            session, f"daily:{today}", "daily", daily_at, now, "pending" if due else "nothing_due"
        )
    ready = (ReminderBatch.due_at <= now,)
    if not due:
        close_open_batches(session, "nothing_due", *ready)
    batch = session.scalar(
        select(ReminderBatch)
        .where(ReminderBatch.status.in_(OPEN), *ready)
        .order_by(ReminderBatch.due_at.desc(), ReminderBatch.id.desc())
        .limit(1)
    )
    if batch:
        close_open_batches(session, "replaced", *ready, ReminderBatch.id != batch.id)
    session.commit()
    return batch


def is_free(batch: ReminderBatch, now: datetime) -> bool:
    return batch.status == "pending" or batch.claimed_at <= now - CLAIM_LEASE


def claim(session: Session, batch_id: int, now: datetime) -> bool:
    """Only one tab gets True. The check and the change are one database step."""
    batch = current_batch(session, now)
    if batch is None or batch.id != batch_id:
        return False
    result = session.execute(
        update(ReminderBatch)
        .where(
            ReminderBatch.id == batch_id,
            or_(
                ReminderBatch.status == "pending",
                (ReminderBatch.status == "claimed")
                & (ReminderBatch.claimed_at <= now - CLAIM_LEASE),
            ),
        )
        .values(status="claimed", claimed_at=now)
    )
    session.commit()
    return result.rowcount == 1


def acknowledge(session: Session, batch_id: int, now: datetime) -> None:
    session.execute(
        update(ReminderBatch)
        .where(ReminderBatch.id == batch_id, ReminderBatch.status == "claimed")
        .values(status="delivered", delivered_at=now)
    )
    session.commit()


def todays_snooze(session: Session, now: datetime) -> ReminderBatch | None:
    """The snooze in force: still waiting, or already rung today."""
    return session.scalar(
        select(ReminderBatch)
        .where(
            ReminderBatch.kind == "snooze",
            ReminderBatch.status.in_([*OPEN, "delivered"]),
            or_(ReminderBatch.due_at > now, ReminderBatch.local_date == local_date(now)),
        )
        .order_by(ReminderBatch.id.desc())
        .limit(1)
    )


def snooze(session: Session, hours: int, request_id: str, now: datetime) -> None:
    key = f"snooze:{request_id}"
    if session.scalar(select(ReminderBatch.id).where(ReminderBatch.batch_key == key)):
        return
    if not due_plants(session, now):
        raise NotAllowed("No plant is due, so there is nothing to snooze")
    current_batch(session, now)
    close_open_batches(session, "replaced")
    add_batch(session, key, "snooze", now + timedelta(hours=hours), now, "pending")
    session.commit()


def cancel_snooze(session: Session, now: datetime) -> None:
    close_open_batches(
        session, "cancelled", ReminderBatch.kind == "snooze", ReminderBatch.due_at > now
    )
    session.commit()


def change_reminder_time(session: Session, new_time: str, now: datetime) -> None:
    settings = get_settings(session)
    if new_time == settings.reminder_time:
        return
    settings.reminder_time = new_time
    today = local_date(now)
    if check_time_on(today, reminder_time(settings)) > now:
        # A later time today should still ring today, even if the old time has passed.
        batch = session.scalar(
            select(ReminderBatch).where(ReminderBatch.batch_key == f"daily:{today}")
        )
        if batch:
            session.delete(batch)
