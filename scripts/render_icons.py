#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Draw the PNG icons from the two SVG drawings in data/.

    python scripts/render_icons.py

Run it again whenever either SVG changes; tests/test_icon_art.py fails if you forget.
24 px and below come from the small drawing (no lettering), larger sizes from the full one
(docs/DECISIONS.md, D12). Qt's own SVG renderer is used, the same one the app and KDE use,
so no extra tool is needed.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
ASSETS = ROOT / "src" / "phosphor_calculator" / "assets" / "icons"
SMALL_UP_TO = 24
SIZES = (16, 24, 32, 48, 64, 128, 256, 512)


def render(svg: Path, size: int) -> QImage:
    renderer = QSvgRenderer(str(svg))
    if not renderer.isValid():
        raise SystemExit(f"{svg} is not a valid SVG")
    image = QImage(size, size, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    renderer.render(painter)
    painter.end()
    return image


def source_for(size: int) -> Path:
    return DATA / ("phosphor-calculator-small.svg" if size <= SMALL_UP_TO else "phosphor-calculator.svg")


def main() -> int:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])  # noqa: F841
    ASSETS.mkdir(parents=True, exist_ok=True)
    (DATA / "icons").mkdir(exist_ok=True)
    for size in SIZES:
        image = render(source_for(size), size)
        for folder in (DATA / "icons", ASSETS):
            image.save(str(folder / f"phosphor-calculator-{size}.png"))
    for name in ("phosphor-calculator.svg", "phosphor-calculator-small.svg"):
        shutil.copyfile(DATA / name, ASSETS.parent / name)
    # tests/test_icon_art.py compares these, so a changed drawing can't ship with old PNGs
    sums = "".join(f"{hashlib.sha256((DATA / n).read_bytes()).hexdigest()}  {n}\n"
                   for n in ("phosphor-calculator-small.svg", "phosphor-calculator.svg"))
    for folder in (DATA / "icons", ASSETS):
        (folder / "SOURCES.sha256").write_text(sums)
    print(f"wrote {len(SIZES)} sizes to data/icons and {ASSETS.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
