# 🌿 My Plant Sanctuary

A personal, photo-first indoor plant care dashboard that starts with a sample list of 17 houseplants. Recognize your own plants by their pictures, receive daily reminders, and track manual watering without external messaging apps or watering hardware.

**Status: Phase 3 built, plus home Wi-Fi access.** The app shows what to check today, records watering and moist soil, and reminds you at 8:30 AM India time in the browser. The calendar, history page, journal and analytics come in Phase 4.

## Features planned
- Individual plant photographs, names, nicknames and locations.
- Daily consolidated browser notification at **8:30 AM IST (Asia/Kolkata)**.
- Today dashboard, overdue checks, watering calendar and history.
- Mark as watered, still moist, snooze and undo.
- Editable care rules, plant inventory, journal and analytics.
- Local database.

## How it works
Open the app in Chrome or Edge, grant notification permission, and leave the tab open while the computer is awake. At 08:30 IST the app checks due plants. Click the notification to see their photos and care instructions. Check soil before watering, then record the outcome. If the soil is moist, postpone the check. Missed reminders appear when you reopen the app. No alert is needed when no plants are due. Native notifications may be delayed by browser or OS settings; a closed tab or switched-off computer cannot reliably deliver alerts in V1.

## Technology stack
React, Vite, Tailwind CSS, Python FastAPI, SQLAlchemy, SQLite, APScheduler and Web Notifications API. Local-first; no Telegram, WhatsApp, email, sensors, pumps, hosted backend or paid services.

## Getting started
You need Python 3.11 or newer, and Chrome or Edge. A fresh copy from GitHub also needs [Node.js](https://nodejs.org/) 20.19+, or 22.12+, because the built screens (`frontend/dist`) are not stored there. The start script builds them on the first run.

Your photos and records are not in GitHub either. A fresh copy starts with the 17 plants, but no photos or watering history.

Open a terminal in this folder and run:

- Mac or Linux: `python3 scripts/start.py`
- Windows: `py scripts\start.py`

The first run needs internet to install what the app uses. It then opens the [local dashboard](http://localhost:8000). Press Ctrl+C in the terminal to stop. Restarting never overwrites your edits or records.

### Every day: the Today page
Today lists overdue plants first, then plants due today and plants that still need a first soil check. Upcoming and completed plants are below. Dates follow India time.

Feel the soil, then choose **Check soil** on the plant:

- Yes, and I have watered it: saves the watering. The next check is the watering date plus the plant's check interval. You can pick an earlier date if you forgot to record it.
- No, it is still moist: the plant is checked again after a quarter of its check interval, rounded up (1 day for ferns, 3 for snake plants, 4 for ZZ plants), unless you pick another date. If its next check is already later than that, the later date stays.
- Yes, but I have not watered it yet: keeps the plant on the Today list. You see this only for a first check or when you check early.

**Undo** takes back a plant's last record and restores its earlier check date. Undone records stay in the database, marked as undone.

### Reminders
Open **Settings** in the app.

**On the computer.** Choose **Allow alerts**, then **Send a test alert**. Keep the tab open and pin it (right-click the tab, Pin), because browsers can put unused tabs to sleep. The computer must be awake. If you miss the alert, it appears when you come back. If no alert shows on a Mac, open System Settings, Notifications, and allow your browser.

**On your phone.** The app sends nothing to your phone. In your phone's own reminders app, make one reminder, "Check plant soil", that repeats daily at 8:30 AM. Open this app to see which plants are due.

**Snooze** on the Today page moves the reminder for all due plants by 1, 2 or 3 hours.

### Phones and other computers on your Wi-Fi
1. On the computer that runs the app, open **Settings**, then **Phones and other computers**, and choose **Open with this PIN** (6 numbers) or **Open without a PIN**. Do not reuse a PIN from a bank card or phone.
2. On the other device, join the same Wi-Fi and type the address shown there, starting with `http://`. Enter the PIN once, if you set one.
3. If neither address opens, check that the computer is awake and its firewall allows Python to accept connections. Guest Wi-Fi often blocks devices from reaching each other.

- **What others can do:** record soil checks, and add, edit or archive plants and photos. Only the computer itself can change the reminder time, alerts or PIN.
- **Alerts do not reach other devices.** Browsers allow them only on secure addresses. Set a daily reminder on each device.
- **To stop sharing:** choose **Close to other devices**, or change the PIN to sign everyone out.
- **On a Mac:** while access is open, the app announces its name on the Wi-Fi, so that the `.local` address works.
- **On other networks:** the app also answers on any other Wi-Fi the computer joins, with the same PIN setting. Close access before you use public Wi-Fi. The connection is not encrypted.

### My Plants
Search by name, nickname or location, or filter by location. Use **Edit** to correct details, replace the photo or archive the plant. Archived plants keep their records and can be restored. Set **Show** to **Archived plants** to find them.

Photos can be JPEG, PNG or WebP, up to 20 MB. The app saves a smaller copy in `local_data/photos/` and keeps the earlier photo file. Keep your originals somewhere else too.

While you check the pots, note any brown fronds, sparse growth, spotted leaves, compact soil, and pots with a hidden water reservoir.

### Running the steps by hand
```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
python -m backend.seed
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --no-proxy-headers
```

### Tests
```bash
pip install -r backend/requirements-dev.txt
python -m pytest
```

## Project structure
```
frontend/            React UI
backend/             API, database, scheduler
seed/plants.json     Provisional plant inventory
local_data/          Private photos and SQLite database (ignored)
tests/               Automated tests
scripts/             Local start script (backup comes in Phase 5)
README.md            This file
```

## Plant care principles
Plant identifications are provisional, especially cultivars. Each pot has an independent check schedule. Dates prompt a soil check, not mandatory watering. Ferns need more consistent moisture; snake and ZZ plants should dry throughout the root zone. Check drainage and reservoir design before watering. Record actual volumes only if measured.

## Privacy and backups
The application refuses other devices until you open access in Settings, and never answers from outside the home network. Keep `local_data/`, `.env`, databases, original and cropped photos, and generated journal images out of Git. Back up the database and photo folder locally with the application stopped, or use a consistent SQLite backup. No third-party notification account is necessary.

## Roadmap
1. Inventory and individual photo crops.
2. Photo-first UI, API and durable watering history.
3. Browser reminders, snooze, missed-reminder handling and tests.
4. Calendar, journal and analytics.
5. Local setup and backup scripts.
