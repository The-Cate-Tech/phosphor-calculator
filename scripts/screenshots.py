#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Take the README's screenshots without a display.

    python scripts/screenshots.py [OUTPUT_FOLDER]      (default: docs/images)

Uses Qt's offscreen platform and a throwaway settings folder, so it never reads or changes
your own history. Offscreen drawing is Qt's own software rendering: fonts and spacing are
real, the window frame of your desktop is not in the picture.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_tmp = tempfile.mkdtemp(prefix="phosphor-calculator-shots.")
os.environ["XDG_CONFIG_HOME"] = _tmp + "/config"
os.environ["XDG_DATA_HOME"] = _tmp + "/data"

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from phosphor_calculator.ui.app import make_app  # noqa: E402
from phosphor_calculator.ui.window import MainWindow  # noqa: E402


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "images"
    out.mkdir(parents=True, exist_ok=True)
    app = make_app(sys.argv[:1])

    win = MainWindow()
    win.resize(360, 680)
    win.show()
    app.processEvents()
    win.grab().save(str(out / "basic-empty.png"))

    for sum_ in ("0.1 + 0.2", "1,250 \u00d7 3", "100 + 10%", "(19.99 + 4.50) \u00d7 2", "1 \u00f7 3"):
        win.entry.setText(sum_)
        win.entry.textEdited.emit(sum_)
        win.equals()
    app.processEvents()
    win._scroll_to_end()
    app.processEvents()
    win.grab().save(str(out / "basic.png"))

    win.press("\u00d7")
    win.press("3")
    app.processEvents()
    win.grab().save(str(out / "basic-typing.png"))

    win.clear()
    for ch in "12 \u00f7 (4 \u2212 4":
        win.entry.type_text(ch)
    win.equals()
    app.processEvents()
    win.grab().save(str(out / "basic-error.png"))
    print(f"wrote 4 screenshots to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
