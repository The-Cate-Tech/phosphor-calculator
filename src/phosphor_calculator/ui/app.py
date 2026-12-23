# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Starting the program: one QApplication, the fonts, the look, the icon, the window."""

from __future__ import annotations

import os
import signal
import sys

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPalette
from PySide6.QtWidgets import QApplication

from .. import APP_ID, APP_NAME, __version__
from . import theme

# The small drawing (no lettering) is used at 24 px and below, where "P-Calc" can't be read (D12).
ICON_SIZES = (16, 24, 32, 48, 64, 128, 256, 512)


def app_icon() -> QIcon:
    icon = QIcon()
    for size in ICON_SIZES:
        png = theme.ASSETS / "icons" / f"phosphor-calculator-{size}.png"
        if png.exists():
            icon.addFile(str(png), QSize(size, size))
    return icon


def _dark(app: QApplication) -> None:
    """Dark whatever the desktop's own style is: the window has one look (D34)."""
    hints = app.styleHints()
    if hasattr(hints, "setColorScheme"):            # Qt 6.8 and newer
        hints.setColorScheme(Qt.ColorScheme.Dark)
    palette = app.palette()
    for role, colour in ((QPalette.Window, theme.STATUS_BG), (QPalette.WindowText, theme.LABEL)):
        palette.setColor(role, QColor(colour))      # the title bar on Wayland takes these
    app.setPalette(palette)


def make_app(argv: list[str]) -> QApplication:
    # GNOME leaves the title bar to the app. Qt's GNOME-style one turns white on a light desktop; this
    # one takes our colours. Desktops that draw title bars themselves, such as KDE, are not affected.
    os.environ.setdefault("QT_WAYLAND_DECORATION", "bradient")
    app = QApplication.instance() or QApplication(argv)
    app.setApplicationName("phosphor-calculator")
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(__version__)
    # Lets the desktop match the window to its menu entry (and so to its icon) on Wayland.
    app.setDesktopFileName(APP_ID)
    _dark(app)
    theme.load_fonts()
    app.setStyleSheet(theme.stylesheet())
    app.setWindowIcon(app_icon())
    return app


def run(argv: list[str]) -> int:
    from .window import MainWindow

    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY") or os.environ.get("QT_QPA_PLATFORM")):
        # Qt's own answer to this is a crash report
        print("No desktop found. In a terminal, try:  phosphor-calculator \"0.1 + 0.2\"", file=sys.stderr)
        return 1
    signal.signal(signal.SIGINT, signal.SIG_DFL)      # Ctrl+C in the terminal closes it
    app = make_app(argv)
    window = MainWindow()
    window.show()
    return app.exec()
