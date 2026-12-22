"""The single background scheduler. Its jobs repeat often and change nothing when all is up to date,
so a sleeping computer or a restart needs no special handling."""

from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from backend.announce import Announcer
from backend.reminders import current_batch, get_settings
from backend.schedule import IST, utc_now


def start_scheduler(engine: Engine, announcer: Announcer) -> BackgroundScheduler:
    def check_alerts():
        with Session(engine) as session:
            current_batch(session, utc_now())

    def check_announcement():
        with Session(engine) as session:
            announcer.update(get_settings(session).wifi_access != "closed")

    scheduler = BackgroundScheduler(
        timezone=IST, job_defaults={"coalesce": True, "max_instances": 1, "misfire_grace_time": None}
    )
    for job in (check_alerts, check_announcement):
        scheduler.add_job(job, "interval", seconds=30, next_run_time=datetime.now(IST))
    scheduler.start()
    return scheduler
