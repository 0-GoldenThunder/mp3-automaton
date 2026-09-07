from pathlib import Path

from PySide6.QtCore import Qt, QThread
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFileDialog, QFrame, QHBoxLayout, QLabel, QMainWindow, QPlainTextEdit,
    QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

import app
from ui.worker import Worker

DARK_QSS = """
* { font-family: "Noto Sans", "DejaVu Sans", sans-serif; font-size: 13px; }
QMainWindow, QWidget { background: #1e2126; color: #d4d7dd; }
QFrame#statusCard {
    background: #262a31; border: 1px solid #343a43; border-radius: 8px;
}
QPushButton {
    background: #2f3540; border: 1px solid #3d444f; border-radius: 6px;
    padding: 7px 14px; color: #e6e8ec;
}
QPushButton:hover { background: #3a4150; }
QPushButton:pressed { background: #2a2f38; }
QPushButton#start { background: #1f6f43; border-color: #278a54; }
QPushButton#start:hover { background: #278a54; }
QPushButton#stop { background: #8a2f2f; border-color: #a83a3a; }
QPushButton#stop:hover { background: #a83a3a; }
QPlainTextEdit {
    background: #14161a; color: #9fdcab; border: 1px solid #343a43;
    border-radius: 6px; font-family: "JetBrains Mono", "DejaVu Sans Mono", monospace;
    font-size: 12px;
}
QSpinBox {
    background: #2f3540; border: 1px solid #3d444f; border-radius: 6px;
    padding: 4px 8px; color: #e6e8ec;
}
QLabel#statusBadge { font-weight: bold; }
QLabel#badgeOn {
    color: #1f6f43; background: #143a24; border-radius: 4px; padding: 2px 10px;
    font-weight: bold;
}
QLabel#badgeOff {
    color: #a83a3a; background: #3a1414; border-radius: 4px; padding: 2px 10px;
    font-weight: bold;
}
QLabel#muted { color: #8a9099; }
"""


def _badge(text, running):
    label = QLabel(text)
    label.setObjectName("badgeOn" if running else "badgeOff")
    return label


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mp3 Automaton")
        self.resize(560, 480)
        self.setMinimumSize(520, 440)
        self.setStyleSheet(DARK_QSS)

        self.worker = Worker()
        self.thread = QThread()
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.thread.start()

        self.worker.status_changed.connect(self._on_status)
        self.worker.log_line.connect(self._append_log)
        self.worker.error.connect(self._on_error)

        self._build()

    def _build(self):
        root = QWidget()
        self.setCentralWidget(root)
        v = QVBoxLayout(root)
        v.setContentsMargins(16, 16, 16, 16)
        v.setSpacing(12)

        # Status card
        card = QFrame()
        card.setObjectName("statusCard")
        cv = QVBoxLayout(card)
        cv.setContentsMargins(14, 12, 14, 12)
        top = QHBoxLayout()
        self.badge = _badge("OFF", False)
        top.addWidget(self.badge)
        top.addStretch()
        cv.addLayout(top)

        self.watch_label = QLabel()
        self.watch_label.setWordWrap(True)
        cv.addWidget(self.watch_label)
        self._refresh_watch_label()
        v.addWidget(card)

        # Log pane
        log_title = QLabel("Activity log")
        log_title.setProperty("muted", True)
        log_title.setObjectName("muted")
        v.addWidget(log_title)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        v.addWidget(self.log, stretch=1)

        # Controls
        controls = QHBoxLayout()
        self.start_btn = QPushButton("Start")
        self.start_btn.setObjectName("start")
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("stop")
        self.stop_btn.setEnabled(False)
        self.dir_btn = QPushButton("Watch folder…")
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(1, 3600)
        self.interval_spin.setValue(self.worker.interval)
        self.interval_spin.setSuffix(" s")

        self.start_btn.clicked.connect(self._on_start)
        self.stop_btn.clicked.connect(self._on_stop)
        self.dir_btn.clicked.connect(self._on_pick_dir)
        self.interval_spin.valueChanged.connect(self.worker.set_interval)

        controls.addWidget(self.start_btn)
        controls.addWidget(self.stop_btn)
        controls.addWidget(self.dir_btn)
        controls.addStretch()
        controls.addWidget(QLabel("Interval:"))
        controls.addWidget(self.interval_spin)
        v.addLayout(controls)

    def _refresh_watch_label(self):
        self.watch_label.setText(f"Watching:  {app.watch_dir.resolve()}")

    def _on_status(self, running):
        self.badge.setText("RUNNING" if running else "OFF")
        self.badge.setObjectName("badgeOn" if running else "badgeOff")
        self.badge.style().unpolish(self.badge)
        self.badge.style().polish(self.badge)
        self.start_btn.setEnabled(not running)
        self.stop_btn.setEnabled(running)

    def _on_pick_dir(self):
        chosen = QFileDialog.getExistingDirectory(self, "Choose watch folder", str(app.watch_dir))
        if chosen:
            self.worker.set_watch_dir(Path(chosen))
            self._refresh_watch_label()

    def _on_start(self):
        self.worker.start()

    def _on_stop(self):
        self.worker.stop()

    def _append_log(self, line):
        self.log.appendPlainText(line)

    def _on_error(self, text):
        self.log.appendPlainText("=== ERROR ===\n" + text)

    def closeEvent(self, event):
        self.worker._running = False
        self.worker.shutdown()
        self.thread.quit()
        self.thread.wait(3000)
        super().closeEvent(event)
