import sys

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Mp3 Automaton")
    window = MainWindow()
    window.show()
    # WSLg/Qt Wayland can map the window off-screen; force it on-screen and focused
    screen = app.primaryScreen().availableGeometry()
    window.move(screen.center() - window.frameGeometry().center())
    window.raise_()
    window.activateWindow()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
