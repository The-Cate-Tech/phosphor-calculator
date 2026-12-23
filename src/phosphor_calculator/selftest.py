# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""`--selftest`: does this copy work, whatever package it came in? Nothing appears on screen
and nothing of yours is read or changed. Every package is put through this (docs/TESTING.md)."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path


def run_selftest() -> int:
    from . import __version__

    bad = 0

    def check(name: str, fine: bool, seen: object = "") -> None:
        nonlocal bad
        bad += not fine
        print(f"{'ok  ' if fine else 'FAIL'} {name}" + ("" if fine else f"  ({seen})"))

    with tempfile.TemporaryDirectory(prefix="phosphor-calculator-selftest.") as tmp:
        os.environ.update(QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=tmp + "/config", XDG_DATA_HOME=tmp + "/data")
        from phosphor_math import evaluate_scientific, format_number

        for text, want in (("0.1 + 0.2", "0.3"), ("1/3*3", "1"), ("100 + 10%", "110"), ("sin(30)", "0.5"),
                           ("\u221a2", "1.414213562373095"), ("2^10", "1024")):
            got = format_number(evaluate_scientific(text).value)
            check(f"{text} = {want}", got == want, got)

        from . import solver

        sol = None
        try:
            sol = solver.solve_and_wait("x^2 - 5x + 6 = 0")
            check("worked steps, in their own process", len(sol.steps) >= 3 and "x = 2 or x = 3" in sol.to_text(), sol.to_text())
        except Exception as err:
            check("worked steps, in their own process", False, err)

        from PySide6.QtCore import qInstallMessageHandler
        from PySide6.QtGui import QFontDatabase

        from .ui import theme
        from .ui.app import app_icon, make_app
        from .ui.icons import icon

        app = make_app(["selftest"])
        old = qInstallMessageHandler(lambda kind, where, text: "propagateSizeHints" in text or print("Qt:", text))
        check("fonts", {"Inter", "Phosphor Signs"} <= set(QFontDatabase.families()), theme.ASSETS)
        check("app icon", not app_icon().isNull())
        check("key icons", not icon("ph.backspace").isNull())
        from .ui.window import MainWindow

        win = MainWindow()
        win.show()
        app.processEvents()
        for key in ("0", "Decimal point", "1", "Plus", "0", "Decimal point", "2", "Equals"):
            win.keys[key].click()
        check("the keys", win.entry.text() == "0.3", win.entry.text())
        win.toggle_scientific()
        check("the arrow", win.panel.isVisible())
        if sol:
            from .odt import write_odt
            from .ui.solution import save_pdf

            pdf, odt = Path(tmp, "a.pdf"), Path(tmp, "a.odt")
            check("PDF", save_pdf(sol, str(pdf)) and pdf.read_bytes()[:5] == b"%PDF-")
            write_odt(sol, str(odt))
            check("document", odt.stat().st_size > 2000)
        win.close()
        qInstallMessageHandler(old)
        check("history file", Path(tmp, "data/phosphor-calculator/history.json").exists())
    print(f"Phosphor Calculator {__version__}, Python {sys.version.split()[0]}: " + (f"{bad} FAILED" if bad else "all fine"))
    return 1 if bad else 0
