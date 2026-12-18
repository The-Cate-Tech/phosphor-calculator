# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Starting the program: one QApplication, the fonts, the look, the icon, the window."""

from __future__ import annotations

import os

from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from .. import APP_NAME, __version__
from . import theme

# The small drawing (no lettering) is used at 48 px and below, where "P-Calc" can't be read (D12).
ICON_SIZES = (16, 24, 32, 48, 64, 128, 256)


def app_icon() -> QIcon:
    icon = QIcon()
    for size in ICON_SIZES:
        png = theme.ASSETS / "icons" / f"phosphor-calculator-{size}.png"
        if png.exists():
            icon.addFile(str(png), QSize(size, size))
    return icon


def make_app(argv: list[str]) -> QApplication:
    app = QApplication.instance() or QApplication(argv)
    app.setApplicationName("phosphor-calculator")
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(__version__)
    # Lets the desktop match the window to its menu entry (and so to its icon) on Wayland.
    app.setDesktopFileName(os.environ.get("FLATPAK_ID") or "phosphor-calculator")
    theme.load_fonts()
    app.setStyleSheet(theme.stylesheet())
    app.setWindowIcon(app_icon())
    return app


def run(argv: list[str]) -> int:
    from .window import MainWindow

    app = make_app(argv)
    window = MainWindow()
    window.show()
    return app.exec()
