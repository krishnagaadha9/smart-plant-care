from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.access import (
    COOKIE,
    COOKIE_SECONDS,
    PinChecker,
    addresses,
    is_signed_in,
    is_this_computer,
    refusal,
    set_access,
)
from backend.announce import Announcer
from backend.care import NotAllowed, add_event, describe, photo_file, today_view, undo_event
from backend.config import FRONTEND_DIST
from backend.database import prepare_database
from backend.models import CareEvent, Plant, Settings
from backend.photos import MAX_UPLOAD_BYTES, BadPhoto, save_photo
from backend.reminders import (
    acknowledge,
    cancel_snooze,
    change_reminder_time,
    claim,
    current_batch,
    due_plants,
    get_settings,
    is_free,
    plant_name,
    snooze,
    todays_snooze,
)
from backend.schedule import utc_now
from backend.scheduler import start_scheduler
from backend.schemas import (
    AccessOut,
    AccessUpdate,
    AlertOut,
    CareRecord,
    PinRequest,
    PlantCreate,
    PlantOut,
    PlantPatch,
    RemindersOut,
    SettingsOut,
    SettingsUpdate,
    SnoozeRequest,
    TodayOut,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.engine = prepare_database()
    app.state.pin_checker = PinChecker()
    app.state.announcer = Announcer()
    scheduler = start_scheduler(app.state.engine, app.state.announcer)
    yield
    scheduler.shutdown()
    app.state.announcer.update(False)
    app.state.engine.dispose()


def get_session(request: Request):
    with Session(request.app.state.engine) as session:
        yield session


Db = Annotated[Session, Depends(get_session)]


def signed_in_only(request: Request, session: Db) -> None:
    if not is_signed_in(request, get_settings(session)):
        raise HTTPException(401, "Enter the PIN to use the app on this device")


def this_computer_only(request: Request) -> None:
    if not is_this_computer(request):
        raise HTTPException(403, "This can be changed only on the computer that runs the app")


app = FastAPI(title="My Plant Sanctuary", lifespan=lifespan)
# Every address with plant data needs a sign-in. The alert and settings ones stay on this computer.
plants = APIRouter(dependencies=[Depends(signed_in_only)])
own = APIRouter(dependencies=[Depends(this_computer_only)])


@app.middleware("http")
async def refuse_strangers(request: Request, call_next):
    problem = refusal(request)
    if problem:
        return JSONResponse({"detail": problem}, 403)
    return await call_next(request)


@app.exception_handler(NotAllowed)
@app.exception_handler(BadPhoto)
def explain(_request: Request, problem: ValueError):
    return JSONResponse({"detail": str(problem)}, 422)


async def photo_upload(request: Request) -> bytes:
    data = bytearray()
    async for part in request.stream():
        data += part
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, f"Choose a photo under {MAX_UPLOAD_BYTES // 1024**2} MB")
    return bytes(data)


def find_plant(session: Session, plant_id: str, include_archived: bool = False) -> Plant:
    plant = session.get(Plant, plant_id)
    if plant is None or (plant.archived_at is not None and not include_archived):
        raise HTTPException(404, "Plant not found")
    return plant


def apply(plant: Plant, details: dict) -> None:
    for name, value in details.items():
        setattr(plant, name, value or None)
    if plant.typical_max_days < plant.typical_min_days:
        raise HTTPException(422, "The longest watering gap must not be shorter than the shortest")


@app.get("/api/health")
def health(session: Db):
    session.execute(text("SELECT 1"))
    return {"status": "ok"}


@plants.get("/api/today")
def get_today(session: Db) -> TodayOut:
    return today_view(session)


@plants.get("/api/plants")
def list_plants(session: Db) -> list[PlantOut]:
    """Every plant, archived ones included. Those have archived_at set."""
    return [describe(session, plant) for plant in session.scalars(select(Plant).order_by(Plant.id))]


@plants.post("/api/plants", status_code=201)
def add_plant(details: PlantCreate, session: Db) -> PlantOut:
    numbers = [int(plant_id[1:]) for plant_id in session.scalars(select(Plant.id))]
    plant = Plant(id=f"P{max(numbers, default=0) + 1:02}")
    apply(plant, details.model_dump())
    session.add(plant)
    session.commit()
    return describe(session, plant)


@plants.patch("/api/plants/{plant_id}")
def update_plant(plant_id: str, changes: PlantPatch, session: Db) -> PlantOut:
    plant = find_plant(session, plant_id, include_archived=True)
    details = changes.model_dump(exclude_unset=True)
    archived = details.pop("archived", None)
    apply(plant, details)
    if archived is not None:
        plant.archived_at = (plant.archived_at or utc_now()) if archived else None
    session.commit()
    return describe(session, plant)


@plants.get("/api/plants/{plant_id}/photo")
def get_photo(plant_id: str, session: Db):
    photo = photo_file(find_plant(session, plant_id, include_archived=True))
    if photo is None:
        raise HTTPException(404, "Photo not added yet")
    return FileResponse(photo, media_type="image/jpeg")


@plants.post("/api/plants/{plant_id}/photo")
def replace_photo(
    plant_id: str, photo: Annotated[bytes, Depends(photo_upload)], session: Db
) -> PlantOut:
    plant = find_plant(session, plant_id, include_archived=True)
    plant.photo_path = save_photo(plant.id, photo)
    session.commit()
    return describe(session, plant)


@plants.post("/api/plants/{plant_id}/events", status_code=201)
def record_care(plant_id: str, record: CareRecord, session: Db) -> PlantOut:
    plant = find_plant(session, plant_id)

    def already_saved() -> bool:
        saved = session.scalar(select(CareEvent).where(CareEvent.request_id == record.request_id))
        if saved and saved.plant_id != plant_id:
            raise HTTPException(409, "This request was already used for another plant")
        return saved is not None

    if not already_saved():
        add_event(session, plant, record)
        try:
            session.commit()
        except IntegrityError:
            # The same click arrived twice at once and the other copy was saved first.
            session.rollback()
            if not already_saved():
                raise
    return describe(session, plant)


@plants.post("/api/events/{event_id}/undo")
def undo(event_id: int, session: Db) -> PlantOut:
    event = session.get(CareEvent, event_id)
    if event is None:
        raise HTTPException(404, "Record not found")
    plant = find_plant(session, event.plant_id)
    undo_event(session, plant, event)
    session.commit()
    return describe(session, plant)


def describe_access(request: Request, settings: Settings) -> AccessOut:
    here = is_this_computer(request)
    return AccessOut(
        this_computer=here,
        wifi_access=settings.wifi_access,
        signed_in=is_signed_in(request, settings),
        addresses=addresses(request.url.port, request.app.state.announcer.running) if here else [],
    )


@app.get("/api/access")
def read_access(request: Request, session: Db) -> AccessOut:
    return describe_access(request, get_settings(session))


@own.put("/api/access")
def open_to_wifi(details: AccessUpdate, request: Request, session: Db) -> AccessOut:
    settings = get_settings(session)
    set_access(settings, "pin" if details.pin else "open", details.pin)
    session.commit()
    request.app.state.announcer.update(True)
    return describe_access(request, settings)


@own.delete("/api/access")
def close_to_wifi(request: Request, session: Db) -> AccessOut:
    settings = get_settings(session)
    set_access(settings, "closed")
    session.commit()
    request.app.state.announcer.update(False)
    return describe_access(request, settings)


@app.post("/api/access/sign-in")
def sign_in(details: PinRequest, request: Request, response: Response, session: Db) -> dict:
    settings = get_settings(session)
    if settings.wifi_access != "pin":
        raise HTTPException(403, "The app does not use a PIN now. Reload this page.")
    request.app.state.pin_checker.check(settings, details.pin, utc_now())
    response.set_cookie(
        COOKIE, settings.access_token, max_age=COOKIE_SECONDS, httponly=True, samesite="strict"
    )
    return {"status": "ok"}


def describe_settings(settings: Settings) -> SettingsOut:
    return SettingsOut(
        timezone=settings.timezone,
        reminder_time=settings.reminder_time,
        notifications_enabled=settings.notifications_enabled,
    )


@own.get("/api/settings")
def read_settings(session: Db) -> SettingsOut:
    return describe_settings(get_settings(session))


@own.put("/api/settings")
def change_settings(changes: SettingsUpdate, session: Db) -> SettingsOut:
    if changes.reminder_time is not None:
        change_reminder_time(session, changes.reminder_time, utc_now())
    settings = get_settings(session)
    if changes.notifications_enabled is not None:
        settings.notifications_enabled = changes.notifications_enabled
    session.commit()
    return describe_settings(settings)


def describe_reminders(session: Session) -> RemindersOut:
    now = utc_now()
    batch = current_batch(session, now)
    snoozed = todays_snooze(session, now)
    alert = None
    if batch and is_free(batch, now):
        alert = AlertOut(id=batch.id, plants=[plant_name(plant) for plant in due_plants(session, now)])
    return RemindersOut(
        notifications_enabled=get_settings(session).notifications_enabled,
        alert=alert,
        snoozed_until=snoozed.due_at if snoozed and snoozed.due_at > now else None,
    )


@own.get("/api/reminders/pending")
def pending_reminders(session: Db) -> RemindersOut:
    return describe_reminders(session)


@own.post("/api/reminders/snooze")
def snooze_reminder(details: SnoozeRequest, session: Db) -> RemindersOut:
    snooze(session, details.hours, details.request_id, utc_now())
    return describe_reminders(session)


@own.delete("/api/reminders/snooze")
def stop_snooze(session: Db) -> RemindersOut:
    cancel_snooze(session, utc_now())
    return describe_reminders(session)


@own.post("/api/reminders/{batch_id}/claim")
def claim_reminder(batch_id: int, session: Db) -> dict:
    """The tab that gets true shows the alert. All others stay quiet."""
    return {"claimed": claim(session, batch_id, utc_now())}


@own.post("/api/reminders/{batch_id}/ack")
def acknowledge_reminder(batch_id: int, session: Db) -> dict:
    acknowledge(session, batch_id, utc_now())
    return {"status": "ok"}


app.include_router(plants)
app.include_router(own)


class Screens(StaticFiles):
    def file_response(self, *args, **kwargs):
        """Browsers must ask for a fresh page each time. An old one names files an update removed."""
        response = super().file_response(*args, **kwargs)
        if response.headers.get("content-type", "").startswith("text/html"):
            response.headers["cache-control"] = "no-cache"
        return response


if FRONTEND_DIST.is_dir():
    app.mount("/", Screens(directory=FRONTEND_DIST, html=True), name="frontend")
