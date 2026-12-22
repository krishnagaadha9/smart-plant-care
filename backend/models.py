from datetime import date, datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TypeDecorator


class UTCDateTime(TypeDecorator):
    """SQLite drops time zones, so convert to UTC going in and label it coming out."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Times must include a time zone")
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect):
        return None if value is None else value.replace(tzinfo=timezone.utc)


class Base(DeclarativeBase):
    pass


class Plant(Base):
    __tablename__ = "plants"
    __table_args__ = (
        CheckConstraint("check_interval_days BETWEEN 1 AND 90", name="ck_plants_interval"),
        CheckConstraint(
            "typical_min_days >= 1 AND typical_max_days >= typical_min_days",
            name="ck_plants_typical_range",
        ),
        Index("ix_plants_next_check_at", "next_check_at"),
    )

    id: Mapped[str] = mapped_column(String(8), primary_key=True)
    common_name: Mapped[str] = mapped_column(String(120))
    nickname: Mapped[str | None] = mapped_column(String(80))
    scientific_name: Mapped[str | None] = mapped_column(String(120))
    identification_confidence: Mapped[str] = mapped_column(String(20))
    location: Mapped[str | None] = mapped_column(String(120))
    photo_path: Mapped[str | None] = mapped_column(String(120))
    drainage_type: Mapped[str] = mapped_column(String(20))
    typical_min_days: Mapped[int]
    typical_max_days: Mapped[int]
    check_interval_days: Mapped[int]
    moisture_rule: Mapped[str] = mapped_column(String(300))
    seasonal_notes: Mapped[str | None] = mapped_column(Text)
    next_check_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    archived_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class CareEvent(Base):
    __tablename__ = "care_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('watered', 'moist', 'snoozed', 'baseline_check')",
            name="ck_care_events_type",
        ),
        Index("ix_care_events_plant_time", "plant_id", "occurred_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    plant_id: Mapped[str] = mapped_column(ForeignKey("plants.id"))
    event_type: Mapped[str] = mapped_column(String(20))
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime)
    moisture_observation: Mapped[str | None] = mapped_column(String(20))
    volume_ml: Mapped[int | None]
    notes: Mapped[str | None] = mapped_column(Text)
    previous_next_check_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    request_id: Mapped[str] = mapped_column(String(64), unique=True)
    undone_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class Settings(Base):
    """One row, added by the migration."""

    __tablename__ = "settings"
    __table_args__ = (CheckConstraint("id = 1", name="ck_settings_one_row"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    timezone: Mapped[str] = mapped_column(String(40))
    reminder_time: Mapped[str] = mapped_column(String(5))
    notifications_enabled: Mapped[bool]
    # For other devices on the Wi-Fi: closed, pin or open. The other two are set only for pin.
    wifi_access: Mapped[str] = mapped_column(String(10))
    pin_hash: Mapped[str | None] = mapped_column(String(200))
    access_token: Mapped[str | None] = mapped_column(String(64))


class ReminderBatch(Base):
    """One alert that covers every plant due at that moment."""

    __tablename__ = "reminder_batches"
    __table_args__ = (
        CheckConstraint("kind IN ('daily', 'snooze')", name="ck_reminder_batches_kind"),
        Index("ix_reminder_batches_status", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    batch_key: Mapped[str] = mapped_column(String(80), unique=True)
    local_date: Mapped[date]
    kind: Mapped[str] = mapped_column(String(10))
    # pending, claimed, delivered, nothing_due, replaced, missed or cancelled
    status: Mapped[str] = mapped_column(String(12))
    due_at: Mapped[datetime] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    claimed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    delivered_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
