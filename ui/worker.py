import logging
import threading
import traceback
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal, Slot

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
        try:
            self.interval = max(1, int(app._settings.get("interval", 10)))
        except (TypeError, ValueError):
            self.interval = 10
        self._running = False
        self._timer = None
        self._cancel_event = threading.Event()

    def request_stop(self):
        # Thread-safe: the UI calls this directly so an in-flight scan/process
        # sees cancellation before the queued stop slot can run.
        self._cancel_event.set()

    def _finish_stop(self):
        if not self._running:
            return
        self._running = False
        if self._timer is not None:
            self._timer.stop()
        self.status_changed.emit(False)
        self.log_line.emit("Watcher stopped")

    @Slot()
    def setup(self):
        if self._timer is not None:
            return
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._tick)
        app.add_log_handler(_QtLogHandler(self.log_line.emit))
        app.log_existing_files()

    @Slot(int)
    def set_interval(self, seconds):
        self.interval = max(1, int(seconds))
        app.set_interval(self.interval)
        if self._timer is not None and self._timer.isActive():
            self._timer.start(self.interval * 1000)

    @Slot()
    def start(self):
        if self._running:
            return
        self._cancel_event.clear()
        self._running = True
        self.status_changed.emit(True)
        self.log_line.emit(f"Watcher started — watching {app.watch_dir} every {self.interval}s")
        self._tick()

    @Slot()
    def _tick(self):
        if not self._running:
            return
        if self._cancel_event.is_set():
            self._finish_stop()
            return
        try:
            app.process_once(self._cancel_event)
        except Exception:
            self.error.emit(traceback.format_exc())
        if self._cancel_event.is_set():
            self._finish_stop()
            return
        if self._running and self._timer is not None:
            self._timer.start(self.interval * 1000)

    @Slot()
    def stop(self):
        self._cancel_event.set()
        self._finish_stop()

    @Slot(str)
    def set_watch_dir(self, path):
        app.set_watch_dir(Path(path))
        self.log_line.emit(f"Watch directory set to {path}")

    @Slot()
    def shutdown(self):
        self._cancel_event.set()
        self._running = False
        if self._timer is not None:
            self._timer.stop()
