import copy
from datetime import datetime
from html import escape
from pathlib import Path

from PySide6.QtCore import QRect, QSettings, QSize, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QKeySequence, QPainter, QPen, QShortcut
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPushButton,
    QScrollArea, QSizeGrip, QSpinBox, QTabWidget, QTextEdit, QVBoxLayout, QWidget,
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

FIELD_COLORS_DARK = {
    "artist": "#60a5fa",
    "album": "#4ade80",
    "albumartist": "#c084fc",
    "title": "#fbbf24",
    "conductor": "#fb7185",
    "composer": "#22d3ee",
    "publisher": "#f472b6",
    "rating": "#a3e635",
}
FIELD_COLORS_LIGHT = {
    "artist": "#2563eb",
    "album": "#15803d",
    "albumartist": "#7c3aed",
    "title": "#b45309",
    "conductor": "#be123c",
    "composer": "#0e7490",
    "publisher": "#be185d",
    "rating": "#4d7c0f",
}


def field_colors(theme):
    return FIELD_COLORS_LIGHT if QColor(theme["bg"]).lightness() > 128 else FIELD_COLORS_DARK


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
QLabel#badgeStopping {{
    color: {t['amber']}; background: {_rgba(t['amber'], 0.14)};
    border: 1px solid {_rgba(t['amber'], 0.40)}; border-radius: 11px;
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
QComboBox {{ padding-right: 28px; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox::down-arrow {{ image: none; width: 0; height: 0; }}
QSpinBox:focus, QLineEdit:focus, QComboBox:focus {{ border-color: {t['accent']}; }}
QLineEdit[invalid="true"] {{ border-color: {t['red']}; }}
QLineEdit[dragOver="true"] {{ border-color: {t['accent']}; background: {t['bg']}; }}
QComboBox QAbstractItemView {{
    background: {t['surface']}; color: {t['text']}; border: 1px solid {t['border']};
    selection-background-color: {t['accent']}; selection-color: white; outline: 0;
    padding: 4px;
}}
QComboBox QAbstractItemView::item {{ padding: 6px 8px; min-height: 22px; }}

QSpinBox#numberSpin {{ padding: 6px 2px; min-width: 48px; max-width: 58px; }}
QPushButton#stepBtn {{
    background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 7px;
    padding: 0; color: {t['text']}; font-size: 16px; font-weight: 600;
}}
QPushButton#stepBtn:hover {{ border-color: {t['accent']}; color: {t['accent']}; }}
QPushButton#stepBtn:pressed {{ background: {t['bg']}; }}
QPushButton#stepBtn:disabled {{ color: {t['muted']}; background: {t['bg']}; }}
QLabel#unitLabel {{ color: {t['muted']}; font-size: 12px; }}
QCheckBox {{ color: {t['text']}; spacing: 6px; }}

QTabWidget::pane {{
    border: 1px solid {t['border']}; border-radius: 8px; background: {t['bg']};
    top: -1px;
}}
QTabBar::tab {{
    background: transparent; color: {t['muted']}; padding: 8px 14px;
    border: 1px solid transparent; border-top-left-radius: 7px; border-top-right-radius: 7px;
}}
QTabBar::tab:hover {{ color: {t['text']}; }}
QTabBar::tab:selected {{
    color: {t['text']}; background: {t['surface']}; border-color: {t['border']};
    border-bottom-color: {t['surface']};
}}
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QFrame#previewCard {{
    background: {t['log_bg']}; border: 1px solid {t['border']}; border-radius: 8px;
}}
QFrame#previewCard QLabel {{ background: transparent; }}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {t['border']}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {t['muted']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QToolTip {{ background: {t['surface']}; color: {t['text']}; border: 1px solid {t['border']}; padding: 4px 8px; }}
"""


def _badge(text, state="off"):
    label = QLabel(text)
    name = {"on": "badgeOn", "stopping": "badgeStopping"}.get(state, "badgeOff")
    label.setObjectName(name)
    label.setAlignment(Qt.AlignCenter)
    label.setFixedHeight(24)
    return label


class ThemedComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._arrow_color = QColor("#7d8591")
        self.setCursor(Qt.PointingHandCursor)
        self.activated.connect(lambda _: QTimer.singleShot(0, self.hidePopup))

    def set_arrow_color(self, color):
        self._arrow_color = QColor(color)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        pen = QPen(self._arrow_color, 1.8)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        x = self.width() - 15
        y = self.height() // 2
        painter.drawLine(x - 4, y - 2, x, y + 2)
        painter.drawLine(x, y + 2, x + 4, y - 2)
        painter.end()


class SampleDropEdit(QLineEdit):
    def __init__(self, on_drop, parent=None):
        super().__init__(parent)
        self._on_drop = on_drop
        self._drag_valid = False
        self.setReadOnly(True)
        self.setAcceptDrops(True)
        self.setDragEnabled(False)
        self.setToolTip("Drop one MP3 from the watch folder here, or use Browse…")

    @staticmethod
    def _single_mp3(event):
        mime = event.mimeData()
        if not mime.hasUrls():
            return None
        urls = mime.urls()
        if len(urls) != 1 or not urls[0].isLocalFile():
            return None
        path = Path(urls[0].toLocalFile())
        return path if path.suffix.lower() == ".mp3" else None

    def _set_drag_over(self, active):
        self.setProperty("dragOver", active)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def dragEnterEvent(self, event):
        if self._single_mp3(event) is not None:
            self._drag_valid = True
            self._set_drag_over(True)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if self._drag_valid:
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._drag_valid = False
        self._set_drag_over(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        path = self._single_mp3(event)
        self._drag_valid = False
        self._set_drag_over(False)
        if path is None:
            event.ignore()
            return
        event.acceptProposedAction()
        self._on_drop(path)


class TrimCheckBox(QCheckBox):
    def __init__(self, field_label, theme, parent=None):
        super().__init__(parent)
        self._theme = theme
        self._hover = False
        self.setFixedSize(26, 26)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(f"Trim leading numbers/symbols for {field_label}")
        self.setAccessibleName(f"Trim leading numbers/symbols for {field_label}")

    def set_theme(self, theme):
        self._theme = theme
        self.update()

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.update()

    def paintEvent(self, event):
        t = self._theme
        enabled = self.isEnabled()
        checked = self.isChecked()
        side = 18
        x = (self.width() - side) // 2
        y = (self.height() - side) // 2
        if not enabled:
            fill = t["border"] if checked else t["surface"]
            border = t["border"]
            check_color = t["muted"]
        elif checked:
            fill = t["accent"]
            border = t["accent"]
            check_color = "#ffffff"
        else:
            fill = t["surface"]
            border = t["accent"] if self._hover else t["border"]
            check_color = t["accent"]

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        if enabled and self.hasFocus():
            ring = QColor(t["accent"])
            ring.setAlpha(110)
            painter.setPen(QPen(ring, 1.5))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(x - 2, y - 2, side + 4, side + 4, 7, 7)
        painter.setPen(QPen(QColor(border), 1.5))
        painter.setBrush(QColor(fill))
        painter.drawRoundedRect(x, y, side, side, 5, 5)
        if checked:
            painter.setPen(QPen(QColor(check_color), 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawLine(x + 4, y + 9, x + 7, y + 12)
            painter.drawLine(x + 7, y + 12, x + 14, y + 5)
        painter.end()


class StarRatingWidget(QWidget):
    valueChanged = Signal(int)

    def __init__(self, value=0, theme=None, parent=None):
        super().__init__(parent)
        self._value = max(0, min(5, int(value or 0)))
        self._theme = theme or {}
        self._hover = None
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(122, 30)
        self.setAccessibleName("Rating")
        self.setAccessibleDescription("Use 0-5 or Left/Right to change; Delete clears to 0.")
        self._update_tooltip()

    def set_theme(self, theme):
        self._theme = theme
        self.update()

    def value(self):
        return self._value

    def setValue(self, value):
        value = max(0, min(5, int(value or 0)))
        if value == self._value:
            self._update_tooltip()
            return
        self._value = value
        self._update_tooltip()
        self.update()
        self.valueChanged.emit(self._value)

    def _update_tooltip(self):
        rating = app.stars_to_rating(self._value)
        self.setToolTip(
            f"{app.rating_stars_text(rating)}  {rating}\n"
            "Click a star to set it; click the same star again to clear (0)."
        )

    def sizeHint(self):
        return QSize(122, 30)

    @staticmethod
    def _star_at(x):
        star_width = 22
        x0 = (122 - star_width * 5) // 2
        if x < x0 or x >= x0 + star_width * 5:
            return None
        return min(5, int((x - x0) // star_width) + 1)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            star = self._star_at(event.position().x())
            if star is not None:
                self.setValue(0 if star == self._value else star)
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.isEnabled():
            star = self._star_at(event.position().x())
            if star != self._hover:
                self._hover = star
                self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self._hover = None
        self.update()
        super().leaveEvent(event)

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key.Key_0, Qt.Key.Key_1, Qt.Key.Key_2, Qt.Key.Key_3, Qt.Key.Key_4, Qt.Key.Key_5):
            self.setValue(int(key) - int(Qt.Key.Key_0))
            event.accept()
            return
        if key in (Qt.Key.Key_Right, Qt.Key.Key_Up):
            self.setValue(self._value + 1)
            event.accept()
            return
        if key in (Qt.Key.Key_Left, Qt.Key.Key_Down):
            self.setValue(self._value - 1)
            event.accept()
            return
        if key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.setValue(0)
            event.accept()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event):
        t = self._theme
        enabled = self.isEnabled()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        if enabled and self.hasFocus():
            ring = QColor(t.get("accent", "#4c8dff"))
            ring.setAlpha(110)
            painter.setPen(QPen(ring, 1.5))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(1, 1, self.width() - 2, self.height() - 2, 6, 6)
        font = painter.font()
        font.setPixelSize(21)
        painter.setFont(font)
        shown = self._hover if enabled and self._hover is not None else self._value
        star_width = 22
        x0 = (self.width() - star_width * 5) // 2
        for index in range(5):
            rect = QRect(x0 + index * star_width, 0, star_width, self.height())
            if not enabled:
                color = t.get("muted", "#7d8591") if index < shown else t.get("border", "#2c313a")
            elif index < shown:
                color = t.get("accent", "#4c8dff") if self._hover is not None else t.get("amber", "#f5b942")
            else:
                color = t.get("border", "#2c313a")
            painter.setPen(QColor(color))
            painter.drawText(rect, Qt.AlignCenter, "★" if index < shown else "☆")
        painter.end()


class NumberStepper(QWidget):
    valueChanged = Signal(int)

    def __init__(self, value=10, minimum=1, maximum=3600, unit="", parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self._spin = QSpinBox()
        self._spin.setObjectName("numberSpin")
        self._spin.setButtonSymbols(QSpinBox.NoButtons)
        self._spin.setAlignment(Qt.AlignCenter)
        self._spin.setRange(minimum, maximum)
        self._spin.setValue(int(value))
        self._spin.valueChanged.connect(self.valueChanged.emit)

        minus = QPushButton("−")
        minus.setObjectName("stepBtn")
        minus.setFixedSize(30, 30)
        minus.setCursor(Qt.PointingHandCursor)
        minus.setAutoRepeat(True)
        minus.setToolTip(f"Decrease by 1")
        minus.clicked.connect(self._spin.stepDown)
        plus = QPushButton("+")
        plus.setObjectName("stepBtn")
        plus.setFixedSize(30, 30)
        plus.setCursor(Qt.PointingHandCursor)
        plus.setAutoRepeat(True)
        plus.setToolTip(f"Increase by 1")
        plus.clicked.connect(self._spin.stepUp)

        layout.addWidget(minus)
        layout.addWidget(self._spin)
        layout.addWidget(plus)
        if unit:
            unit_label = QLabel(unit)
            unit_label.setObjectName("unitLabel")
            layout.addWidget(unit_label)
        self.setFocusProxy(self._spin)

    def value(self):
        return self._spin.value()

    def setValue(self, value):
        self._spin.setValue(int(value))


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


class CoverPathEdit(QWidget):
    def __init__(self, path="", parent=None):
        super().__init__(parent)
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(6)
        self.edit = QLineEdit(str(path or ""))
        self.edit.setReadOnly(True)
        self.edit.setMinimumWidth(240)
        self.edit.setPlaceholderText("Optional default cover file")
        self.edit.textChanged.connect(self._validate)
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._browse)
        clear = QPushButton("Clear")
        clear.clicked.connect(self.edit.clear)
        h.addWidget(self.edit, 1)
        h.addWidget(browse)
        h.addWidget(clear)
        self._validate()

    def _browse(self):
        start = self.edit.text().strip() or str(Path.home())
        chosen, _ = QFileDialog.getOpenFileName(
            self, "Choose global cover image", start,
            "Cover images (*.png *.jpg *.jpeg)",
        )
        if chosen:
            self.edit.setText(chosen)

    def _validate(self):
        text = self.edit.text().strip()
        bad = False
        if text:
            path = Path(text).expanduser()
            bad = path.suffix.lower() not in app.COVER_EXTENSIONS or not path.is_file()
        self.edit.setProperty("invalid", bad)
        self.edit.style().unpolish(self.edit)
        self.edit.style().polish(self.edit)

    def text(self):
        return self.edit.text().strip()

    def setText(self, text):
        self.edit.setText(str(text or ""))


class HistoryImportDialog(QDialog):
    def __init__(self, parent, source):
        super().__init__(parent)
        self.source = Path(source)
        self.plan = None
        self.setWindowTitle("Import history")
        self.setMinimumWidth(560)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        title = QLabel("Import processed-file history")
        title.setObjectName("title")
        layout.addWidget(title)
        source_label = QLabel(str(self.source))
        source_label.setObjectName("path")
        source_label.setWordWrap(True)
        source_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(source_label)
        note = QLabel(
            "Old and new folder roots are optional. Set both to remap paths from a "
            "moved disk/folder; leave both blank to import exact paths."
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        layout.addWidget(note)

        form = QFormLayout()
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(8)
        self.old_root = PathEdit("", must_exist=False)
        self.old_root.edit.setPlaceholderText("Old watch folder root (optional)")
        self.new_root = PathEdit("", must_exist=False)
        self.new_root.edit.setPlaceholderText("New watch folder root (optional)")
        form.addRow("Old folder root", self.old_root)
        form.addRow("New folder root", self.new_root)
        layout.addLayout(form)

        self.preview = QLabel("")
        self.preview.setObjectName("muted")
        self.preview.setWordWrap(True)
        layout.addWidget(self.preview)

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok_button = self.buttons.button(QDialogButtonBox.Ok)
        self.ok_button.setText("Stage import")
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

        self.old_root.edit.textChanged.connect(self._refresh_plan)
        self.new_root.edit.textChanged.connect(self._refresh_plan)
        self._refresh_plan()

    def _refresh_plan(self):
        old_path = self.old_root.path()
        new_path = self.new_root.path()
        if (old_path is None) != (new_path is None):
            self.plan = None
            self.preview.setText("Set both folder roots to remap, or leave both blank.")
            self.ok_button.setEnabled(False)
            return
        try:
            plan = app.plan_history_import(self.source, old_path, new_path)
        except Exception as e:
            self.plan = None
            self.preview.setText(f"Could not read history file: {e}")
            self.ok_button.setEnabled(False)
            return
        self.plan = plan
        parts = [f"{plan['new']} new", f"{plan['duplicates']} duplicate(s)"]
        if plan["remapped"]:
            parts.append(f"{plan['remapped']} remapped")
        self.preview.setText(
            " · ".join(parts) + " — staged until Settings is saved."
        )
        self.ok_button.setEnabled(plan["new"] > 0)


# --------------------------------------------------------------------------
# Settings dialog
# --------------------------------------------------------------------------
class SettingsDialog(QDialog):
    def __init__(self, main, watch_dir, interval, theme, metadata):
        super().__init__(main)
        self.main = main
        self.original_theme = theme
        self._metadata = app._normalize_metadata_config(copy.deepcopy(metadata))
        self._field_rows = {}
        self._sample_path = None
        self._sample_explicit = False
        self._pending_history_import = None
        self._loading = True
        self._colors = field_colors(main.t)
        self.setWindowTitle("Settings")
        self.setWindowFlag(Qt.FramelessWindowHint, True)
        self.setMinimumSize(700, 600)
        self.resize(780, 680)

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
        v.setContentsMargins(16, 14, 16, 14)
        v.setSpacing(10)
        root.addWidget(body, 1)

        self.tabs = QTabWidget()
        v.addWidget(self.tabs, 1)
        self._build_general_tab(watch_dir, interval, theme)
        self._build_metadata_tab()

        self.hint = QLabel("")
        self.hint.setWordWrap(True)
        self.hint.setObjectName("muted")
        v.addWidget(self.hint)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        v.addWidget(buttons)

        self._watch_timer = QTimer(self)
        self._watch_timer.setSingleShot(True)
        self._watch_timer.setInterval(250)
        self._watch_timer.timeout.connect(self._refresh_sample)
        self.watch_edit.edit.textChanged.connect(self._on_watch_text_changed)

        self._load_config_to_widgets()
        self._load_initial_sample()
        self._loading = False
        self._rebuild_source_options()
        self._refresh_preview()
        self.on_theme_changed()

    def _build_general_tab(self, watch_dir, interval, theme):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight)
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(12)

        self.watch_edit = PathEdit(watch_dir, must_exist=True)
        self.interval_stepper = NumberStepper(interval, 1, 3600, "sec")
        self.theme_combo = ThemedComboBox()
        self.theme_combo.addItems(THEMES.keys())
        self.theme_combo.setCurrentText(theme)
        self.theme_combo.activated.connect(self._on_theme_activated)
        self.embed_cb = QCheckBox("Embed cover art")
        self.embed_cb.setChecked(self._metadata["embed_cover"])
        self.local_cover_cb = QCheckBox("Use local cover.png / JPG if present (overrides global)")
        self.local_cover_cb.setChecked(self._metadata["local_cover"])
        self.local_cover_cb.setToolTip(
            "Look for cover.png, cover.jpg, or cover.jpeg beside the MP3 first. "
            "If none is found, use the global cover file."
        )
        self.global_cover_edit = CoverPathEdit(self._metadata["global_cover"])
        self.global_cover_edit.setToolTip("Optional cover used when no local cover overrides it")
        self.embed_cb.toggled.connect(self._on_cover_changed)
        self.local_cover_cb.toggled.connect(self._on_cover_changed)
        self.global_cover_edit.edit.textChanged.connect(self._on_cover_changed)

        history_widget = QWidget()
        history_layout = QVBoxLayout(history_widget)
        history_layout.setContentsMargins(0, 0, 0, 0)
        history_layout.setSpacing(4)
        history_row = QHBoxLayout()
        history_row.setSpacing(6)
        self.history_label = QLabel("")
        self.history_label.setObjectName("muted")
        history_row.addWidget(self.history_label)
        history_row.addStretch()
        import_btn = QPushButton("Import…")
        import_btn.clicked.connect(self._import_history)
        export_btn = QPushButton("Export…")
        export_btn.clicked.connect(self._export_history)
        history_row.addWidget(import_btn)
        history_row.addWidget(export_btn)
        history_layout.addLayout(history_row)
        self.history_status = QLabel("")
        self.history_status.setObjectName("muted")
        self.history_status.setWordWrap(True)
        history_layout.addWidget(self.history_status)
        self._update_history_status()

        form.addRow(self._lbl("Watch folder"), self.watch_edit)
        form.addRow(self._lbl("Scan every"), self.interval_stepper)
        form.addRow(self._lbl("Theme"), self.theme_combo)
        form.addRow(self._lbl("Cover art"), self.embed_cb)
        form.addRow(self._lbl("Local cover"), self.local_cover_cb)
        form.addRow(self._lbl("Global cover file"), self.global_cover_edit)
        form.addRow(self._lbl("History"), history_widget)
        layout.addLayout(form)
        note = QLabel("Path and metadata mapping are on the Metadata tab.")
        note.setObjectName("muted")
        layout.addWidget(note)
        layout.addStretch()
        self.tabs.addTab(page, "General")

    def _build_metadata_tab(self):
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)
        scroll.setWidget(content)
        page_layout.addWidget(scroll)

        sample_row = QHBoxLayout()
        sample_row.setSpacing(6)
        sample_row.addWidget(self._lbl("Sample file"))
        self.sample_edit = SampleDropEdit(self._set_sample_path)
        self.sample_edit.setPlaceholderText("No MP3 found in watch folder")
        sample_row.addWidget(self.sample_edit, 1)
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._choose_sample)
        sample_row.addWidget(browse)
        refresh = QPushButton("Refresh")
        refresh.setToolTip("Pick the first MP3 in the watch folder and clear the saved sample")
        refresh.clicked.connect(self._on_refresh_sample)
        sample_row.addWidget(refresh)
        layout.addLayout(sample_row)

        path_card = QFrame()
        path_card.setObjectName("previewCard")
        path_layout = QVBoxLayout(path_card)
        path_layout.setContentsMargins(10, 8, 10, 8)
        self.path_preview = QLabel("")
        self.path_preview.setWordWrap(True)
        self.path_preview.setTextFormat(Qt.RichText)
        self.path_preview.setTextInteractionFlags(Qt.TextSelectableByMouse)
        path_layout.addWidget(self.path_preview)
        layout.addWidget(path_card)

        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(6)
        grid.setColumnStretch(2, 1)
        for column, text in enumerate(("", "Field", "Source", "Value / fixed text", "Default", "Trim")):
            header = QLabel(text)
            header.setObjectName("muted")
            if column == 5:
                header.setAlignment(Qt.AlignCenter)
            grid.addWidget(header, 0, column)

        for row_index, (key, label) in enumerate(app.METADATA_FIELDS, start=1):
            dot = QLabel("●")
            dot.setAlignment(Qt.AlignCenter)
            dot.setFixedWidth(16)
            field_label = QLabel(label)
            combo = ThemedComboBox()
            combo.setMinimumWidth(220)
            if key == "rating":
                spec = self._metadata["fields"][key]
                fixed_edit = StarRatingWidget(app.rating_to_stars(spec["fixed"]), self.main.t)
                default_edit = StarRatingWidget(app.rating_to_stars(spec["default"]), self.main.t)
            else:
                fixed_edit = QLineEdit()
                fixed_edit.setMinimumWidth(130)
                fixed_edit.setPlaceholderText("Fixed text")
                default_edit = QLineEdit()
                default_edit.setMinimumWidth(130)
                default_edit.setPlaceholderText("Fallback (optional)")
            trim_cb = TrimCheckBox(label, self.main.t)
            combo.currentIndexChanged.connect(lambda _i, k=key: self._on_row_changed(k))
            if key == "rating":
                fixed_edit.valueChanged.connect(lambda _v, k=key: self._on_row_changed(k))
                default_edit.valueChanged.connect(lambda _v, k=key: self._on_row_changed(k))
            else:
                fixed_edit.textChanged.connect(lambda _t, k=key: self._on_row_changed(k))
                default_edit.textChanged.connect(lambda _t, k=key: self._on_row_changed(k))
            trim_cb.stateChanged.connect(lambda _s, k=key: self._on_row_changed(k))
            grid.addWidget(dot, row_index, 0)
            grid.addWidget(field_label, row_index, 1)
            grid.addWidget(combo, row_index, 2)
            grid.addWidget(fixed_edit, row_index, 3)
            grid.addWidget(default_edit, row_index, 4)
            grid.addWidget(trim_cb, row_index, 5, Qt.AlignCenter)
            self._field_rows[key] = {
                "dot": dot,
                "field": field_label,
                "combo": combo,
                "fixed": fixed_edit,
                "default": default_edit,
                "trim": trim_cb,
            }
        layout.addLayout(grid)

        result_title = QLabel("LIVE RESULT")
        result_title.setObjectName("muted")
        layout.addWidget(result_title)
        result_card = QFrame()
        result_card.setObjectName("previewCard")
        result_layout = QVBoxLayout(result_card)
        result_layout.setContentsMargins(10, 8, 10, 8)
        self.result_preview = QLabel("")
        self.result_preview.setWordWrap(True)
        self.result_preview.setTextFormat(Qt.RichText)
        self.result_preview.setTextInteractionFlags(Qt.TextSelectableByMouse)
        result_layout.addWidget(self.result_preview)
        layout.addWidget(result_card)
        layout.addStretch()
        self.tabs.addTab(page, "Metadata")

    @staticmethod
    def _lbl(text):
        l = QLabel(text)
        l.setObjectName("muted")
        return l

    def _set_hint(self, text, error=False):
        if not hasattr(self, "hint"):
            return
        self.hint.setText(text)
        color = self.main.t["red"] if error else self.main.t["muted"]
        self.hint.setStyleSheet(f"color: {color};")

    def _watch_root(self):
        path = self.watch_edit.path()
        return path if path is not None else None

    def _find_first_mp3(self, root):
        if root is None or not root.is_dir():
            return None
        try:
            return next(iter(sorted(root.rglob("*.mp3"))), None)
        except OSError:
            return None

    def _sample_is_valid(self, sample=None, root=None):
        sample = self._sample_path if sample is None else sample
        root = self._watch_root() if root is None else root
        if sample is None or root is None or not sample.is_file():
            return False
        try:
            sample.resolve().relative_to(root.resolve())
            return True
        except ValueError:
            return False

    def _load_initial_sample(self):
        root = self._watch_root()
        saved = app.get_sample_file()
        if saved is not None and self._sample_is_valid(saved, root):
            self._sample_path = saved
            self._sample_explicit = True
        else:
            self._sample_path = self._find_first_mp3(root)
            self._sample_explicit = False
        self._update_sample_edit()

    def _sample_parts(self):
        root = self._watch_root()
        sample = self._sample_path
        if root is None or sample is None or not self._sample_is_valid(sample):
            return [], ""
        try:
            rel = sample.resolve().relative_to(root.resolve())
        except ValueError:
            return [], ""
        parts = rel.parts
        folders = list(parts[:-1]) if parts else []
        filename = Path(parts[-1]).stem if parts else ""
        return folders, filename

    def _update_sample_edit(self):
        self.sample_edit.setText(str(self._sample_path) if self._sample_path else "")

    def _on_watch_text_changed(self):
        if not self._loading:
            self._watch_timer.start()

    def _refresh_sample(self):
        if not self._sample_is_valid():
            self._sample_path = self._find_first_mp3(self._watch_root())
            self._sample_explicit = False
        self._update_sample_edit()
        if not self._loading:
            self._rebuild_source_options()
            self._refresh_preview()

    def _on_refresh_sample(self):
        self._watch_timer.stop()
        self._sample_path = self._find_first_mp3(self._watch_root())
        self._sample_explicit = False
        self._update_sample_edit()
        self._rebuild_source_options()
        self._refresh_preview()

    def _choose_sample(self):
        start = str(self._watch_root() or Path.home())
        chosen, _ = QFileDialog.getOpenFileName(self, "Choose sample MP3", start, "MP3 files (*.mp3)")
        if chosen:
            self._set_sample_path(Path(chosen))

    def _set_sample_path(self, candidate):
        candidate = Path(candidate)
        root = self._watch_root()
        if root is None:
            self._set_hint("Choose a valid watch folder first.", error=True)
            return False
        if candidate.suffix.lower() != ".mp3" or not candidate.is_file():
            self._set_hint("Sample file must be an existing .mp3 file.", error=True)
            return False
        try:
            candidate.resolve().relative_to(root.resolve())
        except ValueError:
            self._set_hint("Sample file must be inside the watch folder.", error=True)
            return False
        self._sample_path = candidate
        self._sample_explicit = True
        self._update_sample_edit()
        self._rebuild_source_options()
        self._refresh_preview()
        return True

    def _load_config_to_widgets(self):
        self.embed_cb.setChecked(self._metadata["embed_cover"])
        self.local_cover_cb.setChecked(self._metadata["local_cover"])
        self.global_cover_edit.setText(self._metadata["global_cover"])
        self._update_cover_enabled()
        for key, _label in app.METADATA_FIELDS:
            spec = self._metadata["fields"][key]
            row = self._field_rows[key]
            if key == "rating":
                row["fixed"].setValue(app.rating_to_stars(spec["fixed"]))
                row["default"].setValue(app.rating_to_stars(spec["default"]))
            else:
                row["fixed"].setText(spec["fixed"])
                row["default"].setText(spec["default"])
            row["trim"].setChecked(spec["trim"])
            self._update_row_enabled(key)

    @staticmethod
    def _source_data(spec):
        if spec["source"] == "folder":
            return f"folder:{spec['index']}"
        return spec["source"]

    def _rebuild_source_options(self):
        was_loading = self._loading
        self._loading = True
        folders, _filename = self._sample_parts()
        current_max = 0
        for key, _label in app.METADATA_FIELDS:
            combo = self._field_rows[key]["combo"]
            data = combo.currentData() if combo.count() else self._source_data(self._metadata["fields"][key])
            if data and data.startswith("folder:"):
                try:
                    current_max = max(current_max, int(data.split(":", 1)[1]))
                except ValueError:
                    pass
        max_depth = max(len(folders), current_max, 3)
        for key, _label in app.METADATA_FIELDS:
            row = self._field_rows[key]
            combo = row["combo"]
            desired = combo.currentData() if combo.count() else self._source_data(self._metadata["fields"][key])
            options = [("Disabled", "disabled")]
            if key == "conductor":
                options.append(("Auto (DKM from album)", "auto"))
            for index in range(1, max_depth + 1):
                label = f"Folder {index}"
                if index <= len(folders):
                    label += f' — "{folders[index - 1]}"'
                else:
                    label += " (missing in sample)"
                options.append((label, f"folder:{index}"))
            options.extend((("Filename", "filename"), ("Fixed value", "fixed")))
            combo.clear()
            for label, data in options:
                combo.addItem(label, data)
            match = combo.findData(desired)
            combo.setCurrentIndex(match if match >= 0 else 0)
        self._loading = was_loading
        if not was_loading:
            for key, _label in app.METADATA_FIELDS:
                self._update_row_enabled(key)

    def _update_row_enabled(self, key):
        row = self._field_rows[key]
        data = row["combo"].currentData() or "disabled"
        source = "folder" if data.startswith("folder:") else data
        row["fixed"].setEnabled(source == "fixed")
        row["trim"].setEnabled(source in ("folder", "filename"))

    def _collect_config(self):
        fields = {}
        for key, _label in app.METADATA_FIELDS:
            row = self._field_rows[key]
            data = row["combo"].currentData() or "disabled"
            if data.startswith("folder:"):
                source = "folder"
                index = int(data.split(":", 1)[1])
            else:
                source = data
                index = None
            if key == "rating":
                fixed_value = str(app.stars_to_rating(row["fixed"].value()))
                default_value = str(app.stars_to_rating(row["default"].value()))
            else:
                fixed_value = row["fixed"].text().strip()
                default_value = row["default"].text().strip()
            fields[key] = {
                "source": source,
                "index": index,
                "fixed": fixed_value,
                "default": default_value,
                "trim": row["trim"].isChecked(),
            }
        return app._normalize_metadata_config({
            "embed_cover": self.embed_cb.isChecked(),
            "local_cover": self.local_cover_cb.isChecked(),
            "global_cover": self.global_cover_edit.text(),
            "fields": fields,
        })

    def _on_row_changed(self, key):
        if self._loading:
            return
        self._update_row_enabled(key)
        self._refresh_preview()

    def _update_cover_enabled(self):
        embed = self.embed_cb.isChecked()
        self.local_cover_cb.setEnabled(embed)
        self.global_cover_edit.setEnabled(embed)

    def _on_cover_changed(self, *_):
        if self._loading:
            return
        self._update_cover_enabled()
        self._refresh_preview()

    def _update_history_status(self):
        if not hasattr(self, "history_label"):
            return
        text = f"{len(app.history)} processed file(s)"
        status = ""
        if self._pending_history_import:
            plan = self._pending_history_import
            text += f" · staged import +{plan['new']} (Save to apply)"
            parts = [f"{plan['new']} new", f"{plan['duplicates']} duplicate(s)"]
            if plan["remapped"]:
                parts.append(f"{plan['remapped']} remapped")
            status = "Staged import: " + " · ".join(parts) + "."
        self.history_label.setText(text)
        self.history_status.setText(status)

    def _import_history(self):
        source, _ = QFileDialog.getOpenFileName(
            self, "Import history", str(Path.home()),
            "History files (*.txt);;All files (*)",
        )
        if not source:
            return
        dlg = HistoryImportDialog(self, source)
        if dlg.exec() != QDialog.Accepted or dlg.plan is None:
            return
        self._pending_history_import = dlg.plan
        self._update_history_status()

    def _export_history(self):
        default = str(Path.home() / "mp3-automaton-history.txt")
        destination, _ = QFileDialog.getSaveFileName(
            self, "Export history", default,
            "Text files (*.txt);;All files (*)",
        )
        if not destination:
            return
        try:
            count = app.export_history(Path(destination))
        except Exception as e:
            self.history_status.setText(f"Could not export history: {e}")
            return
        self.history_status.setText(f"Exported {count} history entries to {destination}.")

    def _on_theme_activated(self, index):
        name = self.theme_combo.itemText(index)
        QTimer.singleShot(0, lambda: self._apply_theme_preview(name))

    def _apply_theme_preview(self, name):
        self.theme_combo.hidePopup()
        self.main.apply_theme(name)

    def on_theme_changed(self):
        self._colors = field_colors(self.main.t)
        for key, row in self._field_rows.items():
            color = self._colors[key]
            row["dot"].setStyleSheet(f"color: {color}; font-size: 16px;")
            row["field"].setStyleSheet(f"color: {color}; font-weight: 600;")
            row["trim"].set_theme(self.main.t)
            if key == "rating":
                row["fixed"].set_theme(self.main.t)
                row["default"].set_theme(self.main.t)
        for combo in self.findChildren(ThemedComboBox):
            combo.set_arrow_color(self.main.t["muted"])
        if not self._loading:
            self._refresh_preview()

    def _render_path_html(self, evaluation, cfg, colors):
        t = self.main.t
        root = self._watch_root()
        folder_to_key = {}
        filename_key = None
        for key, _label in app.METADATA_FIELDS:
            spec = cfg["fields"][key]
            if spec["source"] == "folder" and spec["index"]:
                folder_to_key[spec["index"]] = key
            elif spec["source"] == "filename":
                filename_key = key
        chips = []
        for index, folder in enumerate(evaluation["folders"], start=1):
            value = escape(folder)
            if index in folder_to_key:
                key = folder_to_key[index]
                label = escape(app.METADATA_FIELD_LABELS[key])
                chips.append(
                    f'<span style="color:{colors[key]}; font-weight:600">● {label} '
                    f'← Folder {index}: {value}</span>'
                )
            else:
                chips.append(f'<span style="color:{t["muted"]}">Folder {index}: {value}</span>')
        if evaluation["filename"]:
            value = escape(evaluation["filename"])
            if filename_key:
                label = escape(app.METADATA_FIELD_LABELS[filename_key])
                chips.append(
                    f'<span style="color:{colors[filename_key]}; font-weight:600">● {label} '
                    f'← Filename: {value}</span>'
                )
            else:
                chips.append(f'<span style="color:{t["muted"]}">Filename: {value}</span>')
        root_text = escape(str(root)) if root is not None else "(no watch folder)"
        body = " &nbsp;›&nbsp; ".join(chips) if chips else "No path values in this sample."
        return (
            f'<span style="color:{t["muted"]}">Watch root: {root_text}</span><br>'
            f'{body}'
        )

    def _source_label(self, key, entry):
        source = entry["source"]
        if source == "folder":
            return f"Folder {entry.get('index')}"
        if source == "auto":
            return "Auto DKM"
        return {"filename": "Filename", "fixed": "Fixed value"}.get(source, source)

    def _format_result_value(self, key, value):
        if key == "rating":
            return (
                f'{escape(app.rating_stars_text(value))} '
                f'<span style="color:{self.main.t["muted"]}">({escape(str(value))})</span>'
            )
        return escape(str(value))

    def _render_result_html(self, evaluation, colors):
        t = self.main.t
        lines = []
        for key, label in app.METADATA_FIELDS:
            entry = evaluation["results"][key]
            field = escape(label)
            color = colors[key]
            status = entry["status"]
            if status == "disabled":
                lines.append(
                    f'<span style="color:{t["muted"]}">● {field}: unchanged (disabled)</span>'
                )
            elif status == "ok":
                lines.append(
                    f'<span style="color:{color}; font-weight:600">● {field}:</span> '
                    f'{self._format_result_value(key, entry["value"])} '
                    f'<span style="color:{t["muted"]}">({escape(self._source_label(key, entry))})</span>'
                )
            elif status == "fallback":
                lines.append(
                    f'<span style="color:{color}; font-weight:600">● {field}:</span> '
                    f'{self._format_result_value(key, entry["value"])} '
                    f'<span style="color:{t["amber"]}">(default fallback — '
                    f'{escape(entry["message"])})</span>'
                )
            else:
                lines.append(f'<span style="color:{t["amber"]}">⚠ {escape(entry["message"])}</span>')
        return "<br>".join(lines)

    def _refresh_preview(self):
        if self._loading:
            return
        cfg = self._collect_config()
        errors = app.validate_metadata_config(cfg)
        if errors:
            self._set_hint("\n".join(errors), error=True)
        else:
            self._set_hint("", error=False)
        self._colors = field_colors(self.main.t)
        root = self._watch_root()
        if self._sample_path and root and self._sample_path.is_file():
            evaluation = app.evaluate_metadata(self._sample_path, cfg, root)
            self.path_preview.setText(self._render_path_html(evaluation, cfg, self._colors))
            self.result_preview.setText(self._render_result_html(evaluation, self._colors))
        else:
            muted = self.main.t["muted"]
            self.path_preview.setText(
                f'<span style="color:{muted}">No MP3 sample found in the watch folder. '
                f'Add an MP3 or choose a sample file to preview.</span>'
            )
            self.result_preview.setText(
                f'<span style="color:{muted}">Metadata preview needs a sample MP3.</span>'
            )

    def _save(self):
        if not self.watch_edit.is_valid():
            self._set_hint("Watch folder does not exist.", error=True)
            return
        self._watch_timer.stop()
        self._refresh_sample()
        errors = app.validate_metadata_config(self._collect_config())
        if errors:
            self._set_hint("\n".join(errors), error=True)
            return
        self.accept()

    def reject(self):
        self.main.apply_theme(self.original_theme)  # undo preview
        super().reject()

    def values(self):
        sample_file = (
            str(self._sample_path)
            if self._sample_explicit and self._sample_path is not None
            else None
        )
        return dict(
            watch_dir=self.watch_edit.path(),
            interval=self.interval_stepper.value(),
            theme=self.theme_combo.currentText(),
            metadata=self._collect_config(),
            sample_file=sample_file,
            history_import=self._pending_history_import,
        )


# --------------------------------------------------------------------------
# Main window
# --------------------------------------------------------------------------
class MainWindow(QMainWindow):
    start_requested = Signal()
    stop_requested = Signal()
    interval_changed = Signal(int)
    watch_dir_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mp3 Automaton")
        self.setWindowFlag(Qt.FramelessWindowHint, True)
        self.resize(620, 520)
        self.setMinimumSize(540, 460)

        self.settings = QSettings("Hijabyulva", "Mp3Automaton")
        theme = self.settings.value("theme", DEFAULT_THEME)
        self.theme_name = theme if theme in THEMES else DEFAULT_THEME

        self._is_running = False
        self._stopping = False
        self._closing = False
        self.worker = Worker()
        self.thread = QThread()
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.setup)
        self.start_requested.connect(self.worker.start)
        self.stop_requested.connect(self.worker.stop)
        self.interval_changed.connect(self.worker.set_interval)
        self.watch_dir_requested.connect(self.worker.set_watch_dir)

        self._restore_settings()
        self._build()
        self.worker.status_changed.connect(self._on_status)
        self.worker.log_line.connect(self._append_log)
        self.worker.error.connect(self._on_error)
        self.apply_theme(self.theme_name)
        self._on_status(False)
        self.thread.start()

    # ---------- settings ----------
    def _restore_settings(self):
        saved_dir = self.settings.value("watch_dir", "")
        if saved_dir and Path(saved_dir).is_dir():
            app.set_watch_dir(Path(saved_dir))
        saved_interval = self.settings.value("interval", type=int)
        if saved_interval:
            self.worker.set_interval(saved_interval)
        self.settings.remove("output_dir")

    def _open_settings(self):
        if not self.settings_btn.isEnabled():
            return
        dlg = SettingsDialog(self, app.watch_dir, self.interval_stepper.value(),
                             self.theme_name, app.get_metadata_config())
        if dlg.exec() != QDialog.Accepted:
            return
        v = dlg.values()

        if v["watch_dir"] and Path(v["watch_dir"]) != app.watch_dir:
            self._set_watch_dir(v["watch_dir"])
            self._refresh_watch_label()
        app.save_metadata_config(v["metadata"])
        app.save_sample_file(v["sample_file"])
        self.interval_stepper.setValue(v["interval"])
        self._apply_interval(v["interval"])
        self.apply_theme(v["theme"])

        self.settings.setValue("watch_dir", str(app.watch_dir))
        self.settings.setValue("interval", int(v["interval"]))
        self.settings.setValue("theme", v["theme"])
        if v.get("history_import"):
            try:
                result = app.apply_history_import(v["history_import"])
            except Exception as e:
                self._log(f"History import failed: {e}", self.t["red"])
            else:
                message = (
                    f"History import: {result['added']} added, "
                    f"{result['duplicates']} duplicate(s) skipped"
                )
                if result.get("remapped"):
                    message += f", {result['remapped']} remapped"
                self._log(message, self.t["green"] if result["added"] else self.t["muted"])
        self._log(f"Settings saved — scan every {v['interval']}s, theme {v['theme']}",
                  self.t["green"])

    def _apply_interval(self, value):
        value = max(1, int(value))
        self.interval_changed.emit(value)
        self.settings.setValue("interval", value)
        app._settings["interval"] = value
        app.save_settings(app._settings)

    def _set_watch_dir(self, path):
        app.set_watch_dir(Path(path))
        self.settings.setValue("watch_dir", str(path))
        self.watch_dir_requested.emit(str(path))

    def apply_theme(self, name):
        self.theme_name = name
        self.t = THEMES[name]
        self.setStyleSheet(build_qss(self.t))
        for combo in self.findChildren(ThemedComboBox):
            combo.set_arrow_color(self.t["muted"])
        for w in self.findChildren(QDialog):  # keep open dialogs in sync
            w.setStyleSheet(build_qss(self.t))
            if hasattr(w, "on_theme_changed"):
                w.on_theme_changed()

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
        self.badge = _badge("●  OFF", "off")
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

        self.interval_stepper = NumberStepper(self.worker.interval, 1, 3600, "s")
        self.interval_stepper.setToolTip("How often the folder is checked")

        self.start_btn.clicked.connect(self._on_start)
        self.stop_btn.clicked.connect(self._on_stop)
        self.interval_stepper.valueChanged.connect(self._apply_interval)

        controls.addWidget(self.start_btn)
        controls.addWidget(self.stop_btn)
        controls.addStretch()
        interval_lbl = QLabel("Check every")
        interval_lbl.setObjectName("muted")
        controls.addWidget(interval_lbl)
        controls.addWidget(self.interval_stepper)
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
    def _set_badge(self, text, state):
        self.badge.setText(text)
        self.badge.setObjectName({"on": "badgeOn", "stopping": "badgeStopping"}.get(state, "badgeOff"))
        self.badge.style().unpolish(self.badge)
        self.badge.style().polish(self.badge)

    def _begin_stopping(self):
        self._stopping = True
        self._set_badge("●  STOPPING", "stopping")
        self.stop_btn.setText("■  Stopping…")
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        self.dir_btn.setEnabled(False)
        self.settings_btn.setEnabled(False)

    def _on_status(self, running):
        self._is_running = bool(running)
        if running:
            self._stopping = False
            self._set_badge("●  RUNNING", "on")
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.stop_btn.setText("■  Stop")
            self.dir_btn.setEnabled(False)
            self.settings_btn.setEnabled(False)  # settings change folders; stop first
        else:
            self._stopping = False
            self._set_badge("●  OFF", "off")
            self.start_btn.setEnabled(not self._closing)
            self.stop_btn.setEnabled(False)
            self.stop_btn.setText("■  Stop")
            self.dir_btn.setEnabled(not self._closing)
            self.settings_btn.setEnabled(not self._closing)
            if self._closing:
                QTimer.singleShot(0, self.close)

    def _toggle_maximize(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def _on_pick_dir(self):
        if not self.dir_btn.isEnabled():
            return
        chosen = QFileDialog.getExistingDirectory(self, "Choose watch folder", str(app.watch_dir))
        if chosen:
            self._set_watch_dir(chosen)
            self._refresh_watch_label()
            self._log(f"Watch folder set to {chosen}", self.t["muted"])

    def _on_open_dir(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(app.watch_dir.resolve())))

    def _on_start(self):
        if self._is_running or self._stopping or self._closing:
            return
        self.start_btn.setEnabled(False)
        self.start_requested.emit()

    def _on_stop(self):
        if self._stopping or not self._is_running:
            return
        self._begin_stopping()
        self.worker.request_stop()
        self.stop_requested.emit()

    def _append_log(self, line):
        self._log(line)

    def _on_error(self, text):
        self._log("ERROR\n" + text, self.t["red"])

    def closeEvent(self, event):
        if self._is_running or self._stopping:
            if not self._closing:
                self._closing = True
                self._begin_stopping()
                self.worker.request_stop()
                self.stop_requested.emit()
            event.ignore()
            return
        self.worker.request_stop()
        self.thread.quit()
        if not self.thread.wait(3000):
            self._closing = True
            event.ignore()
            QTimer.singleShot(100, self.close)
            return
        self._closing = False
        super().closeEvent(event)