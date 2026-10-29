from datetime import datetime
from html import escape
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QThread, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QFrame,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPushButton, QSizeGrip,
    QSpinBox, QTextEdit, QVBoxLayout, QWidget,
)

import app
from ui.worker import Worker

# --------------------------------------------------------------------------
# Themes. Add your own by adding another entry; every key is required.
# --------------------------------------------------------------------------
THEMES = {
    "Dark": dict(
        bg="#16181d", surface="#1e2128", border="#2c313a", text="#d9dce2",
        muted="#7d8591", green="#3ddc84", red="#ff6b6b", amber="#f5b942",
        accent="#4c8dff", log_bg="#0f1115", start="#1f8a50", stop="#b23a3a"),
    "Midnight": dict(
        bg="#0b0e17", surface="#121726", border="#1f2740", text="#c9d1f0",
        muted="#6b7699", green="#5af0a0", red="#ff7a90", amber="#ffc86b",
        accent="#7c9cff", log_bg="#070a12", start="#1c8a5a", stop="#b03a55"),
    "Nord": dict(
        bg="#2e3440", surface="#3b4252", border="#4c566a", text="#eceff4",
        muted="#9aa5b8", green="#a3be8c", red="#bf616a", amber="#ebcb8b",
        accent="#88c0d0", log_bg="#262b35", start="#5e8c6a", stop="#a8505a"),
    "Dracula": dict(
        bg="#282a36", surface="#303341", border="#44475a", text="#f8f8f2",
        muted="#8b92b8", green="#50fa7b", red="#ff5555", amber="#f1fa8c",
        accent="#bd93f9", log_bg="#1e1f29", start="#2f9e57", stop="#c24444"),
    "Solarized Dark": dict(
        bg="#002b36", surface="#073642", border="#18505e", text="#d0d8d8",
        muted="#7f9a9f", green="#a2c23a", red="#e8554f", amber="#d9a521",
        accent="#2aa198", log_bg="#00212b", start="#5f8a14", stop="#b8403b"),
    "Light": dict(
        bg="#f4f5f7", surface="#ffffff", border="#d8dce3", text="#23262d",
        muted="#6b7280", green="#15803d", red="#c62828", amber="#b45309",
        accent="#2563eb", log_bg="#ffffff", start="#1f8a50", stop="#c0392b"),
    "Solarized Light": dict(
        bg="#fdf6e3", surface="#eee8d5", border="#d6cfb7", text="#4a5a60",
        muted="#8a9396", green="#6c8a00", red="#cb4b16", amber="#b58900",
        accent="#268bd2", log_bg="#fffaf0", start="#6c8a00", stop="#cb4b16"),
}
DEFAULT_THEME = "Dark"
MAX_LOG_LINES = 2000


def _rgba(hex_color, alpha):
    c = QColor(hex_color)
    return f"rgba({c.red()}, {c.green()}, {c.blue()}, {alpha})"


def build_qss(t):
    return f"""
* {{ font-family: "Segoe UI Variable", "Segoe UI", "Inter", "Noto Sans", "DejaVu Sans", sans-serif; font-size: 13px; }}
QMainWindow, QWidget#root, QDialog {{ background: {t['bg']}; }}
QLabel {{ color: {t['text']}; background: transparent; }}
QLabel#muted {{ color: {t['muted']}; font-size: 12px; }}
QLabel#title {{ font-size: 15px; font-weight: 600; }}
QLabel#path {{ font-family: "JetBrains Mono", "DejaVu Sans Mono", monospace; font-size: 12px; }}
QWidget#titlebar {{ background: {t['surface']}; border-bottom: 1px solid {t['border']}; }}
QPushButton#winBtn, QPushButton#winClose {{
    background: transparent; border: none; border-radius: 5px; padding: 0;
    color: {t['muted']}; font-size: 14px;
}}
QPushButton#winBtn:hover {{ background: {_rgba(t['text'], 0.10)}; color: {t['text']}; }}
QPushButton#winClose:hover {{ background: {t['red']}; color: white; }}

QFrame#card {{ background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 10px; }}
QFrame#card QLabel {{ border: none; }}

QLabel#badgeOn {{
    color: {t['green']}; background: {_rgba(t['green'], 0.14)};
    border: 1px solid {_rgba(t['green'], 0.40)}; border-radius: 11px;
    padding: 3px 12px; font-weight: 600; font-size: 11px;
}}
QLabel#badgeOff {{
    color: {t['red']}; background: {_rgba(t['red'], 0.14)};
    border: 1px solid {_rgba(t['red'], 0.40)}; border-radius: 11px;
    padding: 3px 12px; font-weight: 600; font-size: 11px;
}}

QPushButton {{
    background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 7px;
    padding: 8px 16px; color: {t['text']};
}}
QPushButton:hover {{ border-color: {t['accent']}; }}
QPushButton:pressed {{ background: {t['bg']}; }}
QPushButton:focus {{ border-color: {t['accent']}; }}
QPushButton:disabled {{ color: {t['muted']}; background: {t['bg']}; border-color: {t['border']}; }}
QPushButton#start {{ background: {t['start']}; border-color: {t['start']}; color: white; font-weight: 600; }}
QPushButton#start:hover {{ border-color: white; }}
QPushButton#start:disabled {{ background: {t['bg']}; border-color: {t['border']}; color: {t['muted']}; }}
QPushButton#stop {{ background: {t['stop']}; border-color: {t['stop']}; color: white; font-weight: 600; }}
QPushButton#stop:hover {{ border-color: white; }}
QPushButton#stop:disabled {{ background: {t['bg']}; border-color: {t['border']}; color: {t['muted']}; }}
QPushButton#ghost {{ background: transparent; border: none; color: {t['muted']}; padding: 4px 8px; }}
QPushButton#ghost:hover {{ color: {t['accent']}; }}
QPushButton#ghost:disabled {{ color: {t['border']}; background: transparent; }}
QWidget#titlebar QPushButton {{ padding: 0 12px; }}

QTextEdit#log {{
    background: {t['log_bg']}; color: {t['text']}; border: 1px solid {t['border']};
    border-radius: 10px; padding: 8px;
    font-family: "JetBrains Mono", "DejaVu Sans Mono", monospace; font-size: 12px;
    selection-background-color: {t['accent']};
}}

QSpinBox, QLineEdit, QComboBox {{
    background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 7px;
    padding: 6px 8px; color: {t['text']}; min-width: 70px;
}}
QSpinBox:focus, QLineEdit:focus, QComboBox:focus {{ border-color: {t['accent']}; }}
QLineEdit[invalid="true"] {{ border-color: {t['red']}; }}
QComboBox QAbstractItemView {{
    background: {t['surface']}; color: {t['text']}; border: 1px solid {t['border']};
    selection-background-color: {t['accent']}; selection-color: white; outline: 0;
}}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {t['border']}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {t['muted']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QToolTip {{ background: {t['surface']}; color: {t['text']}; border: 1px solid {t['border']}; padding: 4px 8px; }}
"""


def _badge(text, running):
    label = QLabel(text)
    label.setObjectName("badgeOn" if running else "badgeOff")
    label.setAlignment(Qt.AlignCenter)
    label.setFixedHeight(24)
    return label


class TitleBar(QWidget):
    """Themed replacement for the OS title bar."""

    def __init__(self, parent=None, allow_maximize=True):
        super().__init__(parent)
        self.setObjectName("titlebar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedHeight(42)
        self.allow_maximize = allow_maximize
        self._drag_offset = None

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return super().mousePressEvent(event)
        window = self.window()
        handle = window.windowHandle()
        if handle is None or not handle.startSystemMove():
            self._drag_offset = event.globalPosition().toPoint() - window.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and event.buttons() & Qt.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self._drag_offset)

    def mouseReleaseEvent(self, event):
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton and self.allow_maximize:
            window = self.window()
            window.showNormal() if window.isMaximized() else window.showMaximized()
        else:
            super().mouseDoubleClickEvent(event)


# --------------------------------------------------------------------------
# Path editor row: line edit + Browse… with live validation
# --------------------------------------------------------------------------
class PathEdit(QWidget):
    def __init__(self, path="", must_exist=True, parent=None):
        super().__init__(parent)
        self.must_exist = must_exist
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(6)
        self.edit = QLineEdit(str(path))
        self.edit.setMinimumWidth(280)
        self.edit.textChanged.connect(self._validate)
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._browse)
        h.addWidget(self.edit, 1)
        h.addWidget(browse)
        self._validate()

    def _browse(self):
        start = self.edit.text() or str(Path.home())
        chosen = QFileDialog.getExistingDirectory(self, "Choose folder", start)
        if chosen:
            self.edit.setText(chosen)

    def _validate(self):
        text = self.edit.text().strip()
        bad = bool(text) and self.must_exist and not Path(text).expanduser().is_dir()
        self.edit.setProperty("invalid", bad)
        self.edit.style().unpolish(self.edit)
        self.edit.style().polish(self.edit)

    def is_valid(self):
        text = self.edit.text().strip()
        if not text:
            return not self.must_exist
        return Path(text).expanduser().is_dir() or not self.must_exist

    def path(self):
        text = self.edit.text().strip()
        return Path(text).expanduser() if text else None


# --------------------------------------------------------------------------
# Settings dialog
# --------------------------------------------------------------------------
class SettingsDialog(QDialog):
    def __init__(self, main, watch_dir, output_dir, interval, theme):
        super().__init__(main)
        self.main = main
        self.original_theme = theme
        self.setWindowTitle("Settings")
        self.setWindowFlag(Qt.FramelessWindowHint, True)
        self.setMinimumWidth(520)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        titlebar = TitleBar(self, allow_maximize=False)
        tb = QHBoxLayout(titlebar)
        tb.setContentsMargins(14, 0, 6, 0)
        tb.setSpacing(8)
        title = QLabel("Settings")
        title.setObjectName("title")
        title.setAttribute(Qt.WA_TransparentForMouseEvents)
        tb.addWidget(title)
        tb.addStretch()
        close_btn = QPushButton("✕")
        close_btn.setObjectName("winClose")
        close_btn.setFixedSize(34, 28)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setToolTip("Close")
        close_btn.clicked.connect(self.reject)
        tb.addWidget(close_btn)
        root.addWidget(titlebar)

        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(20, 18, 20, 16)
        v.setSpacing(14)
        root.addWidget(body, 1)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight)
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(12)

        self.watch_edit = PathEdit(watch_dir, must_exist=True)
        self.output_edit = PathEdit(output_dir or "", must_exist=False)
        self.output_edit.edit.setPlaceholderText("Same as watch folder / default")
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(1, 3600)
        self.interval_spin.setSuffix(" s")
        self.interval_spin.setValue(interval)

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(THEMES.keys())
        self.theme_combo.setCurrentText(theme)
        self.theme_combo.textActivated.connect(self._preview_theme)

        form.addRow(self._lbl("Watch folder"), self.watch_edit)
        form.addRow(self._lbl("Output folder"), self.output_edit)
        form.addRow(self._lbl("Check every"), self.interval_spin)
        form.addRow(self._lbl("Theme"), self.theme_combo)
        v.addLayout(form)

        self.hint = QLabel("")
        self.hint.setObjectName("muted")
        v.addWidget(self.hint)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        v.addWidget(buttons)

    @staticmethod
    def _lbl(text):
        l = QLabel(text)
        l.setObjectName("muted")
        return l

    def _preview_theme(self, name):
        self.theme_combo.hidePopup()
        self.main.apply_theme(name)

    def _save(self):
        if not self.watch_edit.is_valid():
            self.hint.setText("Watch folder does not exist.")
            return
        self.accept()

    def reject(self):
        self.main.apply_theme(self.original_theme)  # undo preview
        super().reject()

    def values(self):
        return dict(
            watch_dir=self.watch_edit.path(),
            output_dir=self.output_edit.path(),
            interval=self.interval_spin.value(),
            theme=self.theme_combo.currentText(),
        )


# --------------------------------------------------------------------------
# Main window
# --------------------------------------------------------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mp3 Automaton")
        self.setWindowFlag(Qt.FramelessWindowHint, True)
        self.resize(620, 520)
        self.setMinimumSize(540, 460)

        self.settings = QSettings("Hijabyulva", "Mp3Automaton")
        theme = self.settings.value("theme", DEFAULT_THEME)
        self.theme_name = theme if theme in THEMES else DEFAULT_THEME
        self.output_dir = self.settings.value("output_dir", "") or None

        self.worker = Worker()
        self.thread = QThread()
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)

        self._restore_settings()
        self.thread.start()

        self.worker.status_changed.connect(self._on_status)
        self.worker.log_line.connect(self._append_log)
        self.worker.error.connect(self._on_error)

        self._build()
        self.apply_theme(self.theme_name)
        self._on_status(False)

    # ---------- settings ----------
    def _restore_settings(self):
        saved_dir = self.settings.value("watch_dir", "")
        if saved_dir and Path(saved_dir).is_dir():
            self.worker.set_watch_dir(Path(saved_dir))
        saved_interval = self.settings.value("interval", type=int)
        if saved_interval:
            self.worker.set_interval(saved_interval)
        self._push_output_dir()

    def _push_output_dir(self):
        # Only applied if your Worker supports it; harmless otherwise.
        if hasattr(self.worker, "set_output_dir"):
            self.worker.set_output_dir(Path(self.output_dir) if self.output_dir else None)

    def _open_settings(self):
        dlg = SettingsDialog(self, app.watch_dir, self.output_dir,
                             self.interval_spin.value(), self.theme_name)
        if dlg.exec() != QDialog.Accepted:
            return
        v = dlg.values()

        if v["watch_dir"] and v["watch_dir"] != app.watch_dir:
            self.worker.set_watch_dir(v["watch_dir"])
            self._refresh_watch_label()
        self.output_dir = str(v["output_dir"]) if v["output_dir"] else None
        self._push_output_dir()
        self.interval_spin.setValue(v["interval"])  # triggers worker.set_interval
        self.apply_theme(v["theme"])

        self.settings.setValue("watch_dir", str(app.watch_dir))
        self.settings.setValue("output_dir", self.output_dir or "")
        self.settings.setValue("interval", v["interval"])
        self.settings.setValue("theme", v["theme"])
        self._log("Settings saved", self.t["muted"])

    def apply_theme(self, name):
        self.theme_name = name
        self.t = THEMES[name]
        self.setStyleSheet(build_qss(self.t))
        for w in self.findChildren(QDialog):  # keep open dialogs in sync
            w.setStyleSheet(build_qss(self.t))

    # ---------- layout ----------
    def _build(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.titlebar = TitleBar(self)
        tb = QHBoxLayout(self.titlebar)
        tb.setContentsMargins(14, 0, 6, 0)
        tb.setSpacing(8)
        title = QLabel("Mp3 Automaton")
        title.setObjectName("title")
        title.setAttribute(Qt.WA_TransparentForMouseEvents)
        tb.addWidget(title)
        tb.addStretch()
        self.badge = _badge("●  OFF", False)
        self.badge.setAttribute(Qt.WA_TransparentForMouseEvents)
        tb.addWidget(self.badge)
        self.settings_btn = QPushButton("⚙  Settings")
        self.settings_btn.setFixedHeight(28)
        self.settings_btn.setCursor(Qt.PointingHandCursor)
        self.settings_btn.setToolTip("Folders, interval and theme (Ctrl+,)")
        self.settings_btn.clicked.connect(self._open_settings)
        tb.addWidget(self.settings_btn)
        for text, name, slot, tip in (
            ("−", "winBtn", self.showMinimized, "Minimize"),
            ("□", "winBtn", self._toggle_maximize, "Maximize"),
            ("✕", "winClose", self.close, "Close"),
        ):
            btn = QPushButton(text)
            btn.setObjectName(name)
            btn.setFixedSize(34, 28)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setToolTip(tip)
            btn.clicked.connect(slot)
            tb.addWidget(btn)
        outer.addWidget(self.titlebar)

        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(20, 18, 20, 18)
        v.setSpacing(14)
        outer.addWidget(body, 1)

        card = QFrame()
        card.setObjectName("card")
        cv = QVBoxLayout(card)
        cv.setContentsMargins(16, 12, 16, 12)
        cv.setSpacing(6)

        row = QHBoxLayout()
        caption = QLabel("WATCHED FOLDER")
        caption.setObjectName("muted")
        row.addWidget(caption)
        row.addStretch()
        self.open_btn = QPushButton("Open")
        self.open_btn.setObjectName("ghost")
        self.open_btn.setCursor(Qt.PointingHandCursor)
        self.open_btn.clicked.connect(self._on_open_dir)
        row.addWidget(self.open_btn)
        self.dir_btn = QPushButton("Change…")
        self.dir_btn.setObjectName("ghost")
        self.dir_btn.setCursor(Qt.PointingHandCursor)
        self.dir_btn.setToolTip("Quickly pick a different folder (Ctrl+O)")
        self.dir_btn.clicked.connect(self._on_pick_dir)
        row.addWidget(self.dir_btn)
        cv.addLayout(row)

        self.watch_label = QLabel()
        self.watch_label.setObjectName("path")
        self.watch_label.setWordWrap(True)
        self.watch_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        cv.addWidget(self.watch_label)
        self._refresh_watch_label()
        v.addWidget(card)

        log_row = QHBoxLayout()
        log_title = QLabel("ACTIVITY LOG")
        log_title.setObjectName("muted")
        log_row.addWidget(log_title)
        log_row.addStretch()
        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("ghost")
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.clicked.connect(lambda: self.log.clear())
        log_row.addWidget(clear_btn)
        v.addLayout(log_row)

        self.log = QTextEdit()
        self.log.setObjectName("log")
        self.log.setReadOnly(True)
        self.log.setPlaceholderText("Nothing yet. Press Start to begin watching.")
        self.log.document().setMaximumBlockCount(MAX_LOG_LINES)
        v.addWidget(self.log, stretch=1)

        controls = QHBoxLayout()
        controls.setSpacing(8)
        self.start_btn = QPushButton("▶  Start")
        self.start_btn.setObjectName("start")
        self.stop_btn = QPushButton("■  Stop")
        self.stop_btn.setObjectName("stop")
        for b in (self.start_btn, self.stop_btn):
            b.setMinimumWidth(100)
            b.setCursor(Qt.PointingHandCursor)

        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(1, 3600)
        self.interval_spin.setValue(self.worker.interval)
        self.interval_spin.setSuffix(" s")
        self.interval_spin.setToolTip("How often the folder is checked")

        self.start_btn.clicked.connect(self._on_start)
        self.stop_btn.clicked.connect(self._on_stop)
        self.interval_spin.valueChanged.connect(self.worker.set_interval)
        self.interval_spin.valueChanged.connect(
            lambda val: self.settings.setValue("interval", val))

        controls.addWidget(self.start_btn)
        controls.addWidget(self.stop_btn)
        controls.addStretch()
        interval_lbl = QLabel("Check every")
        interval_lbl.setObjectName("muted")
        controls.addWidget(interval_lbl)
        controls.addWidget(self.interval_spin)
        controls.addWidget(QSizeGrip(self))
        v.addLayout(controls)

        QShortcut(QKeySequence("Ctrl+O"), self, activated=self._on_pick_dir)
        QShortcut(QKeySequence("Ctrl+L"), self, activated=self.log.clear)
        QShortcut(QKeySequence("Ctrl+,"), self, activated=self._open_settings)

    # ---------- helpers ----------
    def _refresh_watch_label(self):
        path = app.watch_dir.resolve()
        self.watch_label.setText(str(path))
        self.watch_label.setToolTip(str(path))

    def _log(self, line, color=None):
        t = self.t
        ts = datetime.now().strftime("%H:%M:%S")
        if color is None:
            low = line.lower()
            if "error" in low or "fail" in low:
                color = t["red"]
            elif "warn" in low:
                color = t["amber"]
            else:
                color = t["green"]
        body = escape(line).replace("\n", "<br>")
        self.log.append(f'<span style="color:{t["muted"]}">{ts}</span>&nbsp;&nbsp;'
                        f'<span style="color:{color}">{body}</span>')
        sb = self.log.verticalScrollBar()
        sb.setValue(sb.maximum())

    # ---------- slots ----------
    def _on_status(self, running):
        self.badge.setText("●  RUNNING" if running else "●  OFF")
        self.badge.setObjectName("badgeOn" if running else "badgeOff")
        self.badge.style().unpolish(self.badge)
        self.badge.style().polish(self.badge)
        self.start_btn.setEnabled(not running)
        self.stop_btn.setEnabled(running)
        self.dir_btn.setEnabled(not running)
        self.settings_btn.setEnabled(not running)  # settings change folders; stop first

    def _toggle_maximize(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def _on_pick_dir(self):
        if not self.dir_btn.isEnabled():
            return
        chosen = QFileDialog.getExistingDirectory(self, "Choose watch folder", str(app.watch_dir))
        if chosen:
            self.worker.set_watch_dir(Path(chosen))
            self.settings.setValue("watch_dir", chosen)
            self._refresh_watch_label()
            self._log(f"Watch folder set to {chosen}", self.t["muted"])

    def _on_open_dir(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(app.watch_dir.resolve())))

    def _on_start(self):
        self.worker.start()

    def _on_stop(self):
        self.worker.stop()

    def _append_log(self, line):
        self._log(line)

    def _on_error(self, text):
        self._log("ERROR\n" + text, self.t["red"])

    def closeEvent(self, event):
        self.worker._running = False
        self.worker.shutdown()
        self.thread.quit()
        self.thread.wait(3000)
        super().closeEvent(event)