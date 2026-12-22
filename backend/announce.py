"""Makes this computer's .local name work for other devices.

A Mac answers to its .local name only while a program on it announces something on the network. So the
app announces itself while it is open to other devices. Other systems need no help or have no such tool.
"""

import shutil
import subprocess
import sys
from threading import Lock

APP_PORT = 8000


class Announcer:
    def __init__(self):
        self.lock = Lock()
        self.process: subprocess.Popen | None = None

    @property
    def running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def update(self, wanted: bool) -> None:
        """Safe to repeat. It also starts again if macOS ended the announcement."""
        with self.lock:
            if wanted and not self.running:
                self.process = self.start()
            elif not wanted and self.running:
                self.process.terminate()
                self.process.wait(timeout=5)

    def start(self) -> subprocess.Popen | None:
        tool = shutil.which("dns-sd") if sys.platform == "darwin" else None
        if tool is None:
            return None
        return subprocess.Popen(
            [tool, "-R", "My Plant Sanctuary", "_http._tcp", "local", str(APP_PORT)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
