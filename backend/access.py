"""Who may use the app.

The computer that runs it always may. Other devices on the home Wi-Fi get nothing until access is
opened there, with a shared PIN or without one. Everyone else is refused.
"""

import hashlib
import hmac
import secrets
import socket
import subprocess
import sys
from datetime import datetime, timedelta
from ipaddress import ip_address
from threading import Lock
from urllib.parse import urlsplit

from fastapi import HTTPException, Request

from backend.models import Settings

COOKIE = "plant_access"
COOKIE_SECONDS = 180 * 24 * 60 * 60
OWN_NAMES = {"localhost", "127.0.0.1"}
MAX_WRONG_PINS = 5
PIN_PAUSE = timedelta(minutes=5)


def is_home_address(address: str) -> bool:
    try:
        return ip_address(address).is_private
    except ValueError:
        return False


def is_known_host(name: str | None) -> bool:
    """This computer, its .local name, or a home network number. Websites cannot use any of these."""
    if not name:
        return False
    return name in OWN_NAMES or name.endswith(".local") or is_home_address(name)


def is_this_computer(request: Request) -> bool:
    return ip_address(request.client.host).is_loopback and request.url.hostname in OWN_NAMES


def refusal(request: Request) -> str | None:
    """Why a request must not go any further, if there is a reason."""
    if not is_home_address(request.client.host):
        return "Only devices on the home network can open this app"
    if not is_known_host(request.url.hostname):
        return "Unknown address for this app"
    if request.method in {"GET", "HEAD"}:
        return None
    # Browsers say which website a change comes from. Over plain Wi-Fi only Origin is sent.
    origin = request.headers.get("origin")
    from_elsewhere = origin is not None and urlsplit(origin).netloc != request.url.netloc
    if from_elsewhere or request.headers.get("sec-fetch-site", "none") not in {"same-origin", "none"}:
        return "Requests from other websites are refused"
    return None


def hash_pin(pin: str, salt: str) -> str:
    return salt + ":" + hashlib.scrypt(pin.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


def set_access(settings: Settings, access: str, pin: str | None = None) -> None:
    """Access is closed, pin or open. Every change signs the other devices out."""
    settings.wifi_access = access
    settings.pin_hash = hash_pin(pin, secrets.token_hex(16)) if pin else None
    settings.access_token = secrets.token_urlsafe(32) if pin else None


def is_signed_in(request: Request, settings: Settings) -> bool:
    if is_this_computer(request) or settings.wifi_access == "open":
        return True
    cookie = request.cookies.get(COOKIE, "")
    token = settings.access_token
    return token is not None and hmac.compare_digest(cookie.encode(), token.encode())


class PinChecker:
    """Counts wrong PINs from all devices together, so a guesser cannot switch device to go faster."""

    def __init__(self):
        self.lock = Lock()
        self.wrong = 0
        self.paused_until: datetime | None = None

    def check(self, settings: Settings, pin: str, now: datetime) -> None:
        with self.lock:
            if self.paused_until and now < self.paused_until:
                raise HTTPException(429, "Too many wrong PINs. Wait 5 minutes, then try again.")
            salt = settings.pin_hash.split(":")[0]
            if hmac.compare_digest(hash_pin(pin, salt), settings.pin_hash):
                self.wrong = 0
                return
            self.wrong += 1
            if self.wrong >= MAX_WRONG_PINS:
                self.wrong = 0
                self.paused_until = now + PIN_PAUSE
            raise HTTPException(403, "That PIN is not right.")


def network_name() -> str | None:
    """The .local name of this computer, which stays the same when the router changes its number."""
    name = socket.gethostname()
    if sys.platform == "darwin":
        found = subprocess.run(["scutil", "--get", "LocalHostName"], capture_output=True, text=True)
        name = found.stdout.strip() or name
    name = name.split(".")[0]
    return f"{name.lower()}.local" if name else None


def network_number() -> str | None:
    """This computer's number on the Wi-Fi. Nothing is sent: it only asks which way out it would use."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))
            number = probe.getsockname()[0]
        except OSError:
            return None
    return number if is_home_address(number) else None


def addresses(port: int | None, announced: bool) -> list[str]:
    # A Mac that announces nothing cannot be found by name, so do not offer the name then.
    name = network_name() if announced or sys.platform != "darwin" else None
    hosts = [name, network_number()]
    return [f"http://{host}:{port or 80}" for host in hosts if host]

