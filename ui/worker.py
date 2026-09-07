import logging
import time
import traceback
from threading import Event

from PySide6.QtCore import QObject, QThread, Signal

import app


class _QtLogHandler(logging.Handler):
    def __init__(self, emit):
        super().__init__()
        self._emit = emit
        self.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

    def emit(self, record):
        try:
            self._emit(self.format(record))
        except Exception:
            pass


class Worker(QObject):
    status_changed = Signal(bool)
    log_line = Signal(str)
    error = Signal(str)

    def __init__(self):
        super().__init__()
        self.interval = int(app._settings.get("interval", 10))
        self._running = False
        self._stop = Event()

    def set_interval(self, seconds):
        self.interval = max(1, int(seconds))
        app.set_interval(self.interval)

    def start(self):
        if self._running:
            return
        self._running = True
        self.status_changed.emit(True)
        self.log_line.emit(f"Watcher started — watching {app.watch_dir} every {self.interval}s")

    def stop(self):
        if not self._running:
            return
        self._running = False
        self.status_changed.emit(False)
        self.log_line.emit("Watcher stopped")

    def set_watch_dir(self, path):
        app.set_watch_dir(path)
        self.log_line.emit(f"Watch directory set to {path}")

    def run(self):
        app.add_log_handler(_QtLogHandler(self.log_line.emit))
        app.log_existing_files()
        while not self._stop.is_set():
            if self._running:
                try:
                    app.process_once()
                except Exception:
                    self.error.emit(traceback.format_exc())
            self._stop.wait(self.interval)

    def shutdown(self):
        self._stop.set()