# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The Phosphor Modern look: the same calm dark palette the rest of the suite uses.

The colour tokens are fixed suite-wide and copied from Phosphor Photo's ui/theme.py, so
the family looks like one family. Do not change a token here; change it in every app.
Only the calculator-specific rules in `stylesheet()` belong to this file.
"""

from __future__ import annotations

from pathlib import Path

# Phosphor Signs holds the two signs Inter lacks: \u212f and \u221b (scripts/make-signs-font.py)
FAMILIES = ["Inter", "Phosphor Signs", "Noto Sans", "Cantarell", "DejaVu Sans", "sans-serif"]
FONT = ", ".join(f'"{f}"' if f != "sans-serif" else f for f in FAMILIES)

PANEL_BG = "#0d0f13"
PANEL_FACE = "#171a21"
PANEL_EDGE = "#262b35"
VIEW_BG = "#111318"
INPUT_BG = "#14171d"
STATUS_BG = "#0b0d10"
LABEL = "#c4c9d4"
DIM = "#737b8a"
DISABLED = "#4b515d"
HOVER_FG = "#ffffff"
ACCENT = "#8ab4ff"
SELECT_BG = "#24314a"
BTN = "#1b1f27"
BTN_EDGE = "#2a303b"
RED = "#f26b6b"      # status only
GREEN = "#4ade80"    # status only
AMBER = "#f2b25c"    # status only

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def load_fonts() -> list[str]:
    """Register the bundled Inter (SIL OFL 1.1) with Qt. Needs a QGuiApplication."""
    from PySide6.QtGui import QFontDatabase

    families: list[str] = []
    for ttf in sorted((ASSETS / "fonts").glob("*.ttf")):
        fid = QFontDatabase.addApplicationFont(str(ttf))
        if fid >= 0:
            families += QFontDatabase.applicationFontFamilies(fid)
    return families


def stylesheet() -> str:
    return f"""
* {{ font-family: {FONT}; font-size: 13px; }}
QWidget {{ background: {PANEL_BG}; color: {LABEL}; }}
QToolTip {{ background: {PANEL_FACE}; color: {HOVER_FG}; border: 1px solid {PANEL_EDGE}; padding: 4px; }}

QMenu {{ background: {PANEL_FACE}; border: 1px solid {PANEL_EDGE}; padding: 4px; }}
QMenu::item {{ padding: 6px 22px 6px 12px; border-radius: 4px; background: transparent; }}
QMenu::item:selected {{ background: {SELECT_BG}; color: {HOVER_FG}; }}
QMenu::item:disabled {{ color: {DISABLED}; }}
QMenu::separator {{ height: 1px; background: {PANEL_EDGE}; margin: 4px 6px; }}
QMenu::indicator {{ width: 12px; height: 12px; margin-left: 6px; border: 1px solid {BTN_EDGE}; border-radius: 3px; background: {INPUT_BG}; }}
QMenu::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; }}

QPushButton {{ background: {BTN}; border: 1px solid {BTN_EDGE}; border-radius: 5px; padding: 5px 12px; color: {LABEL}; }}
QPushButton:hover {{ border-color: {ACCENT}; color: {HOVER_FG}; }}
QPushButton:pressed {{ background: {SELECT_BG}; border-color: {ACCENT}; }}
QPushButton:disabled {{ color: {DISABLED}; border-color: {PANEL_EDGE}; }}

QToolButton#bar {{ background: transparent; border: 1px solid transparent; border-radius: 6px; padding: 5px; }}
QToolButton#bar:hover {{ background: {BTN}; border-color: {BTN_EDGE}; }}
QToolButton#bar::menu-indicator {{ image: none; }}
QLabel#memory {{ color: {ACCENT}; font-weight: 600; font-size: 12px; background: transparent; padding: 0 6px; }}

/* the tape */
QScrollArea#tape, QWidget#tapeBody {{ background: {PANEL_BG}; border: none; }}
QLabel#tapeEmpty {{ color: {DISABLED}; background: transparent; }}
QPushButton#tapeExpr {{ background: transparent; border: none; border-radius: 5px; padding: 3px 4px; color: {DIM}; font-size: 14px; text-align: right; }}
QPushButton#tapeExpr:hover {{ color: {LABEL}; }}
QPushButton#tapeResult {{ background: transparent; border: none; border-radius: 5px; padding: 3px 6px; color: {LABEL}; font-size: 16px; font-weight: 600; text-align: right; }}
QPushButton#tapeResult:hover {{ color: {HOVER_FG}; background: {PANEL_FACE}; }}

/* the display */
QFrame#display {{ background: {INPUT_BG}; border: 1px solid {PANEL_EDGE}; border-radius: 12px; }}
QFrame#display[focused="true"] {{ border-color: {BTN_EDGE}; }}
QLabel#above {{ color: {DIM}; font-size: 14px; background: transparent; }}
QLabel#below {{ color: {DIM}; font-size: 14px; background: transparent; }}
QLabel#below[state="error"] {{ color: {RED}; }}
QLineEdit#entry {{ background: transparent; border: none; padding: 0; color: {HOVER_FG}; font-weight: 600; selection-background-color: {SELECT_BG}; }}

/* the keys */
QPushButton#key {{ background: {PANEL_FACE}; border: 1px solid {PANEL_EDGE}; border-radius: 10px; padding: 0; color: {HOVER_FG}; font-size: 22px; }}
QPushButton#key:hover {{ background: {BTN}; border-color: {BTN_EDGE}; }}
QPushButton#key:pressed {{ background: {SELECT_BG}; border-color: {ACCENT}; }}
QPushButton#key[role="op"] {{ background: {BTN}; color: {ACCENT}; font-size: 24px; }}
QPushButton#key[role="op"]:hover {{ border-color: {ACCENT}; }}
QPushButton#key[role="op"]:pressed {{ background: {SELECT_BG}; }}
QPushButton#key[role="fn"] {{ background: {BTN}; color: {LABEL}; font-size: 19px; }}
QPushButton#key[role="mem"] {{ background: transparent; border-color: transparent; color: {DIM}; font-size: 13px; font-weight: 600; border-radius: 7px; }}
QPushButton#key[role="mem"]:hover {{ color: {HOVER_FG}; background: {PANEL_FACE}; border-color: {PANEL_EDGE}; }}
QPushButton#key[role="mem"]:pressed {{ background: {SELECT_BG}; border-color: {ACCENT}; }}
QPushButton#key[role="equals"] {{ background: {SELECT_BG}; border-color: {ACCENT}; color: {HOVER_FG}; font-size: 26px; }}
QPushButton#key[role="equals"]:hover {{ background: #2c3c5a; }}
QPushButton#key[role="equals"]:pressed {{ background: {ACCENT}; color: {PANEL_BG}; }}

QPushButton#key[role="sci"] {{ background: transparent; color: {LABEL}; font-size: 17px; }}
QPushButton#key[role="sci"]:hover {{ background: {PANEL_FACE}; color: {HOVER_FG}; border-color: {BTN_EDGE}; }}
QPushButton#key[role="sci"]:pressed {{ background: {SELECT_BG}; border-color: {ACCENT}; }}
QPushButton#key[role="steps"] {{ background: {BTN}; color: {ACCENT}; font-size: 16px; font-weight: 600; }}
QPushButton#key[role="steps"]:hover {{ border-color: {ACCENT}; color: {HOVER_FG}; }}
QToolButton#arrow {{ background: transparent; border: 1px solid transparent; border-radius: 7px; padding: 0; }}
QToolButton#arrow:hover {{ background: {PANEL_FACE}; border-color: {PANEL_EDGE}; }}
QPushButton#angle {{ background: transparent; border: 1px solid transparent; border-radius: 7px; padding: 0; color: {DIM}; font-weight: 600; }}
QPushButton#angle:hover {{ color: {HOVER_FG}; }}
QPushButton#angle:checked {{ background: {SELECT_BG}; border-color: {BTN_EDGE}; color: {HOVER_FG}; }}
QLabel#credit {{ color: {DIM}; font-size: 10px; background: transparent; }}

/* solve with steps */
QLineEdit#problem {{ background: {INPUT_BG}; border: 1px solid {PANEL_EDGE}; border-radius: 8px; padding: 8px 10px; color: {HOVER_FG}; font-size: 17px; selection-background-color: {SELECT_BG}; }}
QLineEdit#problem:focus {{ border-color: {ACCENT}; }}
QPushButton#primary {{ background: {SELECT_BG}; border-color: {ACCENT}; color: {HOVER_FG}; padding: 9px 14px; border-radius: 8px; font-weight: 600; }}
QPushButton#example {{ background: transparent; border: 1px solid {PANEL_EDGE}; border-radius: 14px; padding: 6px 16px; color: {LABEL}; font-size: 14px; }}
QPushButton#example:hover {{ border-color: {ACCENT}; color: {HOVER_FG}; }}
QLabel#solveMessage {{ color: {AMBER}; font-size: 14px; }}
QScrollArea#sheet {{ background: {PANEL_BG}; border: none; }}
QComboBox {{ background: {BTN}; border: 1px solid {BTN_EDGE}; border-radius: 8px; padding: 8px 30px 8px 10px; color: {LABEL}; }}
QComboBox:hover {{ border-color: {ACCENT}; }}
QComboBox::drop-down {{ subcontrol-origin: border; subcontrol-position: center right; border: none; width: 28px; }}
QComboBox::down-arrow {{ image: url("{(ASSETS / 'caret.svg').as_posix()}"); width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{ background: {PANEL_FACE}; border: 1px solid {PANEL_EDGE}; selection-background-color: {SELECT_BG}; color: {LABEL}; }}

QScrollBar:vertical {{ background: {PANEL_BG}; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {PANEL_EDGE}; min-height: 24px; border-radius: 4px; }}
QScrollBar::handle:vertical:hover {{ background: {BTN_EDGE}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QDialog {{ background: {PANEL_BG}; }}
QLabel#aboutTitle {{ color: {HOVER_FG}; font-size: 18px; font-weight: 600; }}
QLabel#aboutText {{ color: {LABEL}; }}
QLabel#aboutDim {{ color: {DIM}; font-size: 12px; }}
"""
