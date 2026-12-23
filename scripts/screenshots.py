#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Take the pictures for the README and the store listing, without a display.

    python scripts/screenshots.py [OUTPUT_FOLDER]      (default: docs/images)

Uses Qt's offscreen platform and a throwaway settings folder, so it never reads or changes
your own history. The window frame of your desktop is not in the picture.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ.setdefault("QT_SCALE_FACTOR", "2")          # sharp on any screen
_tmp = tempfile.mkdtemp(prefix="phosphor-calculator-shots.")
os.environ["XDG_CONFIG_HOME"] = _tmp + "/config"
os.environ["XDG_DATA_HOME"] = _tmp + "/data"

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from phosphor_calculator import solver  # noqa: E402
from phosphor_calculator.ui.app import make_app  # noqa: E402
from phosphor_calculator.ui.solve import SolveWindow  # noqa: E402
from phosphor_calculator.ui.window import MainWindow  # noqa: E402


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "images"
    out.mkdir(parents=True, exist_ok=True)
    app = make_app(sys.argv[:1])

    def shoot(widget, name):
        for _ in range(4):
            app.processEvents()
        widget.grab().save(str(out / f"{name}.png"))

    win = MainWindow()
    win.show()

    def do(sum_):
        win.clear()
        win.entry.type_text(sum_)
        win.equals()
    for s in ("0.1 + 0.2", "1,250 * 3", "100 + 10%", "(19.99 + 4.50) * 2", "1 / 3"):
        do(s)
    shoot(win, "basic")
    win.clear()
    win.entry.type_text("1,5")
    win.equals()
    shoot(win, "basic-error")
    win.toggle_scientific()
    for s in ("2^10", "sin(30)", "\u221a(3^2 + 4^2)", "5!", "2\u03c0 * 6.5"):
        do(s)
    shoot(win, "scientific")
    solve = SolveWindow()
    solve.show()
    shoot(solve, "steps-start")
    solve.input.setText("x\u00b2 \u2212 5x + 6 = 0")
    solve._show(solver.solve_and_wait("x\u00b2 \u2212 5x + 6 = 0"))
    solve.pages.setCurrentIndex(1)
    shoot(solve, "steps")
    solve.input.setText("2x\u00b2 + 3x \u2212 4 = 0")
    solve._show(solver.solve_and_wait("2x\u00b2 + 3x \u2212 4 = 0"))
    shoot(solve, "steps-formula")
    print(f"wrote 6 pictures to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
