# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The line you type the sum into.

It is an ordinary text field, so the arrow keys, selecting, undo and the clipboard all
work as they do everywhere else. On top of that it:

- shows real signs: typing * / - x gives × ÷ − ×
- keeps stray letters out while the scientific panel is closed, and turns "sqrt(", "pi"
  and "e" into √( π ℯ while it is open
- starts a new sum when you type a number straight after a result, and carries on from
  the result when you type a sign (what every pocket calculator does)
- keeps thousands commas in the right places while a number that has them is edited
- cleans everything that arrives some other way: pasted, dropped, or from an input method
"""

from __future__ import annotations

import re

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QClipboard, QFont, QFontMetrics, QKeySequence
from PySide6.QtWidgets import QApplication, QLineEdit, QMenu

MINUS, TIMES, DIVIDE = "\u2212", "\u00d7", "\u00f7"
PI, EULER, ROOT, CUBE_ROOT = "\u03c0", "\u212f", "\u221a", "\u221b"
_PRETTY = {"*": TIMES, "x": TIMES, "X": TIMES, "/": DIVIDE, "-": MINUS, "\u2013": MINUS, "\u00b7": TIMES, "\u22c5": TIMES}
_BASIC = set("0123456789.,+%() eE" + MINUS + TIMES + DIVIDE)
_MORE = set("^!|\u00b2\u00b3\u207b\u00b9" + PI + EULER + ROOT + CUBE_ROOT)
_LETTERS = set("sincotaqrlgbphSINCOTAQRLGBPH")      # what the function names are spelt with
_WORDS = (("sqrt", ROOT), ("cbrt", CUBE_ROOT), ("pi", PI))
_STARTS_NEW = set("0123456789.(" + "sctalSCTAL|" + PI + EULER + ROOT + CUBE_ROOT)
_BINARY = "+" + MINUS + TIMES + DIVIDE
_ENDS_VALUE = set(")%!|\u00b2\u00b3" + PI + EULER)
_GROUPED = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d*)?")
_NUMBER_LEFT = re.compile(r"[\d.,]+(?:[eE][+\-\u2212]?\d+)?$")
FONT_SIZES = (34, 30, 26, 23, 20, 18, 16)   # px: the sum shrinks to stay in view


def prettify(text: str) -> str:
    """The same sum the way a person would write it: real signs, one space each side of a
    sign that sits between two things (2 + 3), none after a sign that belongs to a number
    (−5, 1e+21). Used for pasting and for the tape. It never changes what the sum means."""
    out: list[str] = []
    for c in "".join(text.split()):
        c = _PRETTY.get(c, c)
        last = out[-1] if out else ""
        if c in _BINARY and last and (last.isdigit() or last in _ENDS_VALUE or last == "."):
            out.append(f" {c} ")
        else:
            out.append(c)
    return "".join(out)


class Entry(QLineEdit):
    submitted = Signal()     # Enter or =
    escaped = Signal()       # Esc
    copy_wanted = Signal()   # Ctrl+C with nothing selected

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("entry")
        self.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.setFrame(False)
        self.setMaxLength(2000)
        self.setAccessibleName("Sum")
        self.setInputMethodHints(Qt.ImhPreferNumbers | Qt.ImhNoPredictiveText | Qt.ImhNoAutoUppercase)
        self.fresh = False       # True while the field shows a result nobody has touched yet
        self.scientific = False  # letters and powers can be typed too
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
            self.setStyleSheet(f"QLineEdit {{ font-size: {chosen}px; }}")   # named, or the right-click menu gets it too

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit()

    def _touched(self, _text: str = "") -> None:
        self.fresh = False

    def show_result(self, text: str) -> None:
        self.fresh = True      # before setText, so listeners see a result, not typing
        self.setText(text)
        self.end(False)

    # ------------------------------------------------------------ typing
    def allowed(self, c: str) -> bool:
        return c in _BASIC or c in _MORE or self.scientific and c in _LETTERS

    def type_text(self, text: str) -> None:
        """Type `text` at the cursor, exactly as if the keys had been pressed."""
        if not text:
            return
        at_end = self.cursorPosition() == len(self.text())
        if self.fresh and at_end and not self.hasSelectedText() and text[0] in _STARTS_NEW:
            self.clear()
        self.fresh = False
        text = "".join(_PRETTY.get(c, c) for c in text)
        if text in ("e", "E"):                     # after a digit it is a power of ten, else the number
            before = self.text()[: self.selectionStart() if self.hasSelectedText() else self.cursorPosition()]
            text = "e" if before[-1:].isdigit() or before[-1:] == "." else EULER
        grouped = text.isdigit() and not self.hasSelectedText() and self._grouped_here()
        self.insert(text)
        if grouped:
            self._regroup()
        self._spell()
        self.textEdited.emit(self.text())

    def _spell(self) -> None:
        """sqrt becomes √ and pi becomes π as the last letter is typed."""
        for word, sign in _WORDS:
            at = self.cursorPosition()
            if self.text()[:at].lower().endswith(word):
                self.setSelection(at - len(word), len(word))
                self.insert(sign)

    def insert_value(self, text: str) -> None:
        """Put a whole number in: a clicked result, the memory, the last answer. It takes the
        place of a number being typed (it used to land beside it: 5 and 110 made 5110)."""
        if self.fresh and not self.hasSelectedText():
            self.clear()
        self.fresh = False
        if not self.hasSelectedText():
            at = self.cursorPosition()
            m = _NUMBER_LEFT.search(self.text()[:at])
            if m:
                self.setSelection(m.start(), at - m.start())
        start = self.selectionStart() if self.hasSelectedText() else self.cursorPosition()
        before = self.text()[:start].rstrip()
        if text.startswith(MINUS) and before:
            text = f"({text})"                     # 5 × −3 reads better, and stays right, as 5 × (−3)
        if before[-1:] in _ENDS_VALUE and before:
            text = f" {TIMES} {text}"
        self.insert(text)
        self.textEdited.emit(self.text())

    # ------------------------------------------------------------ thousands commas while editing
    def _token(self) -> tuple[int, int]:
        """Where the number at the cursor starts and ends."""
        s, a = self.text(), self.cursorPosition()
        b = a
        while a > 0 and s[a - 1] in "0123456789.,":
            a -= 1
        while b < len(s) and s[b] in "0123456789.,":
            b += 1
        return a, b

    def _grouped_here(self) -> bool:
        a, b = self._token()
        return bool(_GROUPED.fullmatch(self.text()[a:b]))

    def _regroup(self) -> None:
        a, b = self._token()
        s, at = self.text(), self.cursorPosition()
        token = s[a:b]
        if not re.fullmatch(r"[\d,]*(?:\.\d*)?", token):
            return
        whole, dot, frac = token.replace(",", "").partition(".")
        right = len(s[at:b].replace(",", ""))           # digits to the right of the cursor stay there
        new = re.sub(r"(?<=\d)(?=(?:\d{3})+$)", ",", whole) + dot + frac
        if new != token:
            self.setSelection(a, b - a)
            self.insert(new)
        pos = len(new)
        while right:
            pos -= 1
            right -= new[pos] != ","
        self.setCursorPosition(a + pos)

    def backspace_key(self) -> None:
        self.fresh = False
        grouped = not self.hasSelectedText() and self._grouped_here()
        if grouped and self.text()[: self.cursorPosition()].endswith(","):
            self.backspace()                       # the comma isn't a character of its own
        self.backspace()
        if grouped:
            self._regroup()
        self.textEdited.emit(self.text())

    def _delete_key(self) -> None:
        self.fresh = False
        grouped = not self.hasSelectedText() and self._grouped_here()
        if grouped and self.text()[self.cursorPosition():].startswith(","):
            self.del_()
        self.del_()
        if grouped:
            self._regroup()
        self.textEdited.emit(self.text())

    # ------------------------------------------------------------ everything that isn't a key
    def _clean(self, raw: str) -> str:
        """Pasted text with only what a sum can hold. Words are dropped, functions are kept."""
        text = raw[: self.maxLength() * 2]
        for word, sign in _WORDS:
            text = re.sub(rf"(?i)(?<![a-z]){word}(?![a-z])", sign, text)
        text = re.sub(r"(?i)[a-z]+", lambda m: m.group(0) if m.group(0).lower() in
                      ("x", "e", "sin", "cos", "tan", "asin", "acos", "atan", "ln", "log") else " ", text)
        text = re.sub(r"(?<![\d.])[eE](?![\d])", EULER, text)
        letters = set("sincotalgSINCOTALG")
        text = "".join(c for c in prettify(text) if c in _BASIC or c in _MORE or c in letters)
        return text[: self.maxLength()].strip()

    def paste_clean(self, mode=QClipboard.Clipboard) -> None:
        self._take(QApplication.clipboard().text(mode))

    def _take(self, raw: str) -> None:
        text = self._clean(raw)
        if text:
            self.type_text(text)

    def paste(self) -> None:
        self.paste_clean()

    def dropEvent(self, event) -> None:
        self.setCursorPosition(self.cursorPositionAt(event.position().toPoint()))
        self._take(event.mimeData().text())
        event.acceptProposedAction()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MiddleButton:      # paste what is selected somewhere else
            if QApplication.clipboard().supportsSelection():
                self.setCursorPosition(self.cursorPositionAt(event.position().toPoint()))
                self.paste_clean(QClipboard.Selection)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def inputMethodEvent(self, event) -> None:
        """Text from an input method (IBus, an on-screen keyboard) goes the same way as keys."""
        for c in event.commitString():
            self._key_text(c)
        event.accept()

    def contextMenuEvent(self, event) -> None:
        menu = QMenu(self)
        some, any_ = self.hasSelectedText(), bool(self.text())
        self._fill(menu, some, any_)
        menu.setAttribute(Qt.WA_DeleteOnClose)
        menu.popup(event.globalPos())

    def _fill(self, menu: QMenu, some: bool, any_: bool) -> None:
        def add(label, key, slot, on):
            act = QAction(label, menu)
            act.setShortcut(QKeySequence(key))
            act.setEnabled(on)
            act.triggered.connect(lambda _=False: slot())
            menu.addAction(act)
        add("Undo", QKeySequence.Undo, self.undo, self.isUndoAvailable())
        add("Redo", QKeySequence.Redo, self.redo, self.isRedoAvailable())
        menu.addSeparator()
        add("Cut", QKeySequence.Cut, self.cut, some)
        add("Copy", QKeySequence.Copy, self.copy if some else self.copy_wanted.emit, any_)
        add("Paste", QKeySequence.Paste, self.paste_clean, bool(QApplication.clipboard().text()))
        menu.addSeparator()
        add("Select all", QKeySequence.SelectAll, self.selectAll, any_)

    # ------------------------------------------------------------ keys
    def _key_text(self, text: str) -> None:
        if text == "=":
            self.submitted.emit()
            return
        text = _PRETTY.get(text, text)
        if self.allowed(text):
            self.type_text(text)               # anything else printable is ignored, not typed

    def keyPressEvent(self, event) -> None:
        if event.text() == "," and event.modifiers() & Qt.KeypadModifier:
            self.type_text(".")                    # the decimal key on many European number pads
            return
        key, text = event.key(), event.text()
        mods = event.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier)
        if key in (Qt.Key_Return, Qt.Key_Enter) and not mods:
            self.submitted.emit()
            return
        if key == Qt.Key_Escape:
            self.escaped.emit()
            return
        if event.matches(QKeySequence.Paste):
            self.paste_clean()
            return
        if event.matches(QKeySequence.Copy) and not self.hasSelectedText():
            self.copy_wanted.emit()
            return
        if mods:
            super().keyPressEvent(event)
            return
        if key == Qt.Key_Backspace:
            self.backspace_key()
            return
        if key == Qt.Key_Delete and not text.isprintable():
            self._delete_key()
            return
        if text and text.isprintable():
            self._key_text(text)
            return
        super().keyPressEvent(event)
