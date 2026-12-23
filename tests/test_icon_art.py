# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The app icon: plain SVG every desktop draws alike, and PNGs that match the drawings."""

import hashlib
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
ASSETS = ROOT / "src" / "phosphor_calculator" / "assets"
SVGS = ("phosphor-calculator.svg", "phosphor-calculator-small.svg")


@pytest.mark.parametrize("name", SVGS)
def test_svg_is_plain(name):
    text = (DATA / name).read_text()
    for banned in ("<filter", "<pattern", "<text", "<image", "<style", "<script", "font-family", "c2pa", "<metadata"):
        assert banned not in text, f"{name} must not contain {banned}"
    assert 'viewBox="0 0 256 256"' in text
    assert "Copyright (C) 2026 Dennis Godowsky" in text


@pytest.mark.parametrize("name", SVGS)
def test_svg_renders(app, name):
    from PySide6.QtSvg import QSvgRenderer
    assert QSvgRenderer(str(DATA / name)).isValid()


def test_assets_copy_matches_data():
    for name in SVGS:
        assert (ASSETS / name).read_bytes() == (DATA / name).read_bytes(), name


def test_pngs_are_current():
    """scripts/render_icons.py records the SVG hashes it rendered from."""
    recorded = dict(line.split()[::-1] for line in (DATA / "icons" / "SOURCES.sha256").read_text().splitlines())
    for name in SVGS:
        assert recorded[name] == hashlib.sha256((DATA / name).read_bytes()).hexdigest(), (
            f"{name} changed: run scripts/render_icons.py")
    for size in (16, 24, 32, 48, 64, 128, 256, 512):
        for folder in (DATA / "icons", ASSETS / "icons"):
            assert (folder / f"phosphor-calculator-{size}.png").exists()


def test_lettering_uses_the_suite_colours():
    text = (DATA / "phosphor-calculator.svg").read_text()
    assert "#33ff8a" in text          # phosphor green lettering
    assert "#1a1e27" in text and "#0b0d10" in text           # the suite's dark tile
    assert len(re.findall(r'stroke="#33ff8a"', text)) >= 2   # glow layers under the letters
