from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Confidence = Literal["provisional", "confirmed"]
Drainage = Literal["unknown", "drainage_holes", "reservoir", "no_drainage"]
Moisture = Literal["ready", "moist"]
Pin = Annotated[str, StringConstraints(pattern=r"^[0-9]{6}$")]


def text(limit: int, required: bool = False):
    return Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1 if required else 0, max_length=limit),
    ]


class PlantUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    common_name: text(120, required=True) = None
    nickname: text(80) | None = None
    scientific_name: text(120) | None = None
    identification_confidence: Confidence = None
    location: text(120) | None = None
    drainage_type: Drainage = None
    typical_min_days: int = Field(default=None, ge=1, le=180)
    typical_max_days: int = Field(default=None, ge=1, le=180)
    check_interval_days: int = Field(default=None, ge=1, le=90)
    moisture_rule: text(300, required=True) = None
    seasonal_notes: text(1000) | None = None


class PlantCreate(PlantUpdate):
    common_name: text(120, required=True)
    typical_min_days: int = Field(ge=1, le=180)
    typical_max_days: int = Field(ge=1, le=180)
    check_interval_days: int = Field(ge=1, le=90)
    moisture_rule: text(300, required=True)
    identification_confidence: Confidence = "provisional"
    drainage_type: Drainage = "unknown"


class PlantPatch(PlantUpdate):
    archived: bool = None


class CareRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_type: Literal["baseline_check", "watered", "moist"]
    request_id: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9-]{8,64}$")]
    moisture_observation: Moisture
    watered_on: date | None = None
    volume_ml: int | None = Field(default=None, ge=1, le=20000)
    next_check_on: date | None = None
    notes: text(1000) | None = None
    # The plant's last record when the form was opened, so two people do not record the same check.
    seen_event_id: int | None = None

    @model_validator(mode="after")
    def details_fit_the_event(self):
        if self.event_type == "watered" and self.moisture_observation != "ready":
            raise ValueError("Confirm that the soil was ready before recording a watering")
        if self.event_type == "moist" and self.moisture_observation != "moist":
            raise ValueError("A still moist record needs moist soil")
        if self.event_type != "watered" and (self.watered_on or self.volume_ml):
            raise ValueError("Only a watering takes a watering date or an amount")
        if self.moisture_observation == "ready" and self.next_check_on:
            raise ValueError("Only moist soil takes a next check date")
        return self


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: str
    occurred_at: datetime
    moisture_observation: Moisture | None
    volume_ml: int | None
    notes: str | None
    previous_next_check_at: datetime | None


class PlantOut(BaseModel):
    id: str
    common_name: str
    nickname: str | None
    scientific_name: str | None
    identification_confidence: Confidence
    location: str | None
    photo_url: str | None
    drainage_type: Drainage
    typical_min_days: int
    typical_max_days: int
    check_interval_days: int
    moisture_rule: str
    seasonal_notes: str | None
    next_check_at: datetime | None
    archived_at: datetime | None
    # Counted in India dates. Negative means overdue, None means never checked.
    days_until_check: int | None
    moist_check_on: date
    last_watered_at: datetime | None
    last_event: EventOut | None


class TodayOut(BaseModel):
    today: date
    first_check: list[PlantOut]
    overdue: list[PlantOut]
    due_today: list[PlantOut]
    upcoming: list[PlantOut]
    completed_today: list[PlantOut]


class SettingsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reminder_time: Annotated[str, StringConstraints(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")] = None
    notifications_enabled: bool = None


class SettingsOut(BaseModel):
    timezone: str
    reminder_time: str
    notifications_enabled: bool


class PinRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pin: Pin


class AccessUpdate(BaseModel):
    """No PIN means that every device on the Wi-Fi may use the app."""

    model_config = ConfigDict(extra="forbid")

    pin: Pin | None


class AccessOut(BaseModel):
    this_computer: bool
    wifi_access: Literal["closed", "pin", "open"]
    signed_in: bool
    # Where other devices find the app. Only told to the computer that runs it.
    addresses: list[str]


class SnoozeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hours: int = Field(ge=1, le=3)
    request_id: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9-]{8,64}$")]


class AlertOut(BaseModel):
    id: int
    plants: list[str]


class RemindersOut(BaseModel):
    notifications_enabled: bool
    alert: AlertOut | None
    snoozed_until: datetime | None
