# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The line you type the sum into.

It is an ordinary text field, so the arrow keys, selecting, undo and the clipboard all
work as they do everywhere else. On top of that it:

- shows real signs: typing * / - x gives × ÷ − ×
- keeps stray letters out (basic mode has none), so a slip of the finger is not an error
- starts a new sum when you type a number straight after a result, and carries on from
  the result when you type a sign (what every pocket calculator does)
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QFontMetrics, QKeySequence
from PySide6.QtWidgets import QApplication, QLineEdit

MINUS, TIMES, DIVIDE = "\u2212", "\u00d7", "\u00f7"
_PRETTY = {"*": TIMES, "x": TIMES, "X": TIMES, "/": DIVIDE, "-": MINUS, "\u00b7": TIMES}
_ALLOWED = set("0123456789.,+%() eE" + MINUS + TIMES + DIVIDE)
_STARTS_NEW = set("0123456789.(")
_BINARY = "+" + MINUS + TIMES + DIVIDE
FONT_SIZES = (34, 30, 26, 23, 20, 18, 16)   # px: the sum shrinks to stay in view


def prettify(text: str) -> str:
    """The same sum the way a person would write it: real signs, one space each side of a
    sign that sits between two things (2 + 3), none after a sign that belongs to a number
    (−5, 1e+21). Used for pasting and for the tape. It never changes what the sum means."""
    out: list[str] = []
    for c in "".join(text.split()):
        c = _PRETTY.get(c, c)
        last = out[-1] if out else ""
        if c in _BINARY and last and (last.isdigit() or last in ").%"):
            out.append(f" {c} ")
        else:
            out.append(c)
    return "".join(out)


class Entry(QLineEdit):
    submitted = Signal()     # Enter or =
    escaped = Signal()       # Esc

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("entry")
        self.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.setFrame(False)
        self.setMaxLength(2000)
        self.setAccessibleName("Sum")
        self.fresh = False   # True while the field shows a result nobody has touched yet
        self._px = 0
        self.textEdited.connect(self._touched)
        self.textChanged.connect(self._fit)
        self._fit()

    def _fit(self, _text: str = "") -> None:
        """Pick the largest size at which the whole sum fits; long sums scroll at the smallest."""
        room = max(40, self.width() - 6)
        font = QFont(self.font())
        chosen = FONT_SIZES[-1]
        for px in FONT_SIZES:
            font.setPixelSize(px)
            if QFontMetrics(font).horizontalAdvance(self.text() or "0") <= room:
                chosen = px
                break
        if chosen != self._px:
            self._px = chosen
            # a widget's own style sheet outranks the application's, which fixes the base size
            self.setStyleSheet(f"font-size: {chosen}px;")

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit()

    def _touched(self, _text: str = "") -> None:
        self.fresh = False

    def show_result(self, text: str) -> None:
        self.fresh = True      # before setText, so listeners see a result, not typing
        self.setText(text)
        self.end(False)

    def type_text(self, text: str) -> None:
        """Type `text` at the cursor, exactly as if the keys had been pressed."""
        if not text:
            return
        if self.fresh and not self.hasSelectedText() and text[0] in _STARTS_NEW:
            self.clear()
        self.fresh = False
        self.insert("".join(_PRETTY.get(c, c) for c in text))
        self.textEdited.emit(self.text())

    def backspace_key(self) -> None:
        self.fresh = False
        self.backspace()
        self.textEdited.emit(self.text())

    def paste_clean(self) -> None:
        raw = prettify(QApplication.clipboard().text())
        text = "".join(c for c in raw if c in _ALLOWED)[: self.maxLength()].strip()
        if text:
            self.type_text(text)

    def keyPressEvent(self, event) -> None:
        key, text = event.key(), event.text()
        if key in (Qt.Key_Return, Qt.Key_Enter) or text == "=":
            self.submitted.emit()
            return
        if key == Qt.Key_Escape:
            self.escaped.emit()
            return
        if event.matches(QKeySequence.Paste):
            self.paste_clean()
            return
        if event.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier):
            super().keyPressEvent(event)
            return
        if text and text.isprintable():
            text = _PRETTY.get(text, text)
            if text in _ALLOWED:
                self.type_text(text)
            return   # anything else printable is ignored, not typed
        super().keyPressEvent(event)
