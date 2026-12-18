# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The calculator's window: the tape, the display and the keys. Nothing else is on show.

Every number comes from `phosphor_math`; this file only arranges and displays.
"""

from __future__ import annotations

from fractions import Fraction

from PySide6.QtCore import QByteArray, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QFont, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication, QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QMenu, QPushButton,
    QScrollArea, QSizePolicy, QToolButton, QVBoxLayout, QWidget,
)

from phosphor_math import (
    CalcError, as_fraction_text, evaluate, format_number, plain_number, shown_exactly,
)

from .. import APP_NAME, __version__, store
from . import theme
from .entry import DIVIDE, MINUS, TIMES, Entry, prettify
from .icons import icon

_OPERATORS = set("+%(" + MINUS + TIMES + DIVIDE + "-*/xX")

# (label, role, what it types or does, name for screen readers, tooltip)
_MEMORY_ROW = [
    ("MC", "mem", "@mc", "Memory clear", "Empty the memory"),
    ("MR", "mem", "@mr", "Memory recall", "Put the memory's number into the sum"),
    ("M+", "mem", "@m+", "Memory add", "Add this result to the memory"),
    ("M\u2212", "mem", "@m-", "Memory subtract", "Take this result away from the memory"),
]
_KEY_ROWS = [
    [("C", "fn", "@clear", "Clear", "Clear the sum (Esc)"), ("(", "fn", "(", "Open bracket", ""),
     (")", "fn", ")", "Close bracket", ""), ("", "fn", "@back", "Backspace", "Remove the last character")],
    [("7", "digit", "7", "7", ""), ("8", "digit", "8", "8", ""), ("9", "digit", "9", "9", ""),
     (DIVIDE, "op", DIVIDE, "Divide", "")],
    [("4", "digit", "4", "4", ""), ("5", "digit", "5", "5", ""), ("6", "digit", "6", "6", ""),
     (TIMES, "op", TIMES, "Multiply", "")],
    [("1", "digit", "1", "1", ""), ("2", "digit", "2", "2", ""), ("3", "digit", "3", "3", ""),
     (MINUS, "op", MINUS, "Minus", "")],
    [("0", "digit", "0", "0", ""), (".", "digit", ".", "Decimal point", ""),
     ("%", "fn", "%", "Percent", "100 + 10% = 110,  200 \u00d7 10% = 20"), ("+", "op", "+", "Plus", "")],
]


def _is_sum(text: str) -> bool:
    """True for something to work out (2 + 2), False for a lone number (−5, 1,000)."""
    core = text.strip().lstrip("+-" + MINUS + " ")
    return any(c in _OPERATORS for c in core)


def _elide(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit // 2 - 1] + " \u2026 " + text[-(limit // 2 - 2):]


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.settings = store.load_settings()
        self.tape = store.load_tape() if self.settings["keep_history"] else store.Tape()
        self._exact: dict[str, Fraction] = {}   # a number as shown -> the exact value behind it (D7)
        self._last_value: Fraction | None = None
        self.keys: dict[str, QPushButton] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 8, 12, 12)
        root.setSpacing(8)
        root.addLayout(self._build_bar())
        root.addWidget(self._build_tape(), 1)
        root.addWidget(self._build_display())
        root.addLayout(self._build_keys())

        for line in self.tape.lines:
            self._remember_exact(line.value)
            self._add_row(line)
        self._refresh_memory()
        self._refresh_tape_empty()

        QShortcut(QKeySequence("Ctrl+Shift+C"), self, activated=self.copy_result)
        self.resize(360, 680)
        self.setMinimumSize(320, 560)
        if self.settings["geometry"]:
            self.restoreGeometry(QByteArray.fromHex(self.settings["geometry"].encode("ascii", "ignore")))
        self.entry.setFocus()
        QTimer.singleShot(0, self._scroll_to_end)

    # ------------------------------------------------------------ building
    def _build_bar(self) -> QHBoxLayout:
        bar = QHBoxLayout()
        bar.setContentsMargins(0, 0, 0, 0)
        self.menu_button = QToolButton()
        self.menu_button.setObjectName("bar")
        self.menu_button.setIcon(icon("ph.list", color=theme.DIM))
        self.menu_button.setIconSize(QSize(18, 18))
        self.menu_button.setToolTip("Menu")
        self.menu_button.setAccessibleName("Menu")
        self.menu_button.setFocusPolicy(Qt.NoFocus)
        self.menu_button.setPopupMode(QToolButton.InstantPopup)
        self.menu_button.setMenu(self._build_menu())
        bar.addWidget(self.menu_button)
        bar.addStretch(1)
        self.memory_label = QLabel("M")
        self.memory_label.setObjectName("memory")
        self.memory_label.hide()
        bar.addWidget(self.memory_label)
        return bar

    def _build_menu(self) -> QMenu:
        menu = QMenu(self)
        act = QAction(icon("ph.copy"), "Copy result", self, triggered=self.copy_result)
        act.setShortcut(QKeySequence("Ctrl+Shift+C"))
        menu.addAction(act)
        menu.addAction(QAction(icon("ph.clipboard-text"), "Paste", self, triggered=lambda: self.entry.paste_clean()))
        menu.addSeparator()
        self.act_group = QAction("Show thousands commas (1,000)", self, checkable=True)
        self.act_group.setChecked(self.settings["group_digits"])
        self.act_group.toggled.connect(self._set_grouping)
        menu.addAction(self.act_group)
        self.act_keep = QAction("Keep history between sessions", self, checkable=True)
        self.act_keep.setChecked(self.settings["keep_history"])
        self.act_keep.toggled.connect(self._set_keep_history)
        menu.addAction(self.act_keep)
        menu.addAction(QAction(icon("ph.trash"), "Clear history", self, triggered=self.clear_history))
        menu.addSeparator()
        menu.addAction(QAction(icon("ph.info"), f"About {APP_NAME}", self, triggered=self.show_about))
        return menu

    def _build_tape(self) -> QScrollArea:
        self.tape_area = QScrollArea()
        self.tape_area.setObjectName("tape")
        self.tape_area.setWidgetResizable(True)
        self.tape_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tape_area.setFocusPolicy(Qt.NoFocus)
        body = QWidget()
        body.setObjectName("tapeBody")
        self.tape_layout = QVBoxLayout(body)
        self.tape_layout.setContentsMargins(0, 0, 4, 0)
        self.tape_layout.setSpacing(1)
        self.tape_layout.addStretch(1)
        self.tape_empty = QLabel("Sums you work out appear here.\nClick one to use it again.")
        self.tape_empty.setObjectName("tapeEmpty")
        self.tape_empty.setAlignment(Qt.AlignCenter)
        self.tape_layout.addWidget(self.tape_empty)
        self.tape_layout.addStretch(1)
        self.tape_area.setWidget(body)
        # keep the newest line in view: the bar's range changes after the layout has settled
        self.tape_area.verticalScrollBar().rangeChanged.connect(lambda _lo, hi: self._scroll_to(hi))
        self.tape_rows: list[QWidget] = []
        return self.tape_area

    def _build_display(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("display")
        col = QVBoxLayout(frame)
        col.setContentsMargins(14, 10, 14, 10)
        col.setSpacing(2)
        self.above = QLabel("")
        self.above.setObjectName("above")
        self.above.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.above.setMinimumHeight(20)
        self.above.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.entry = Entry()
        font = QFont(self.entry.font())
        try:   # digits of equal width, so a number doesn't jitter as it grows (Qt 6.7+)
            font.setFeature(QFont.Tag("tnum"), 1)
            self.entry.setFont(font)
        except (AttributeError, TypeError):
            pass
        self.entry.setPlaceholderText("0")
        self.entry.submitted.connect(self.equals)
        self.entry.escaped.connect(self.clear)
        self.entry.textChanged.connect(self._on_text)
        self.below = QLabel("")
        self.below.setObjectName("below")
        self.below.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.below.setMinimumHeight(20)
        self.below.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        col.addWidget(self.above)
        col.addWidget(self.entry)
        col.addWidget(self.below)
        return frame

    def _make_key(self, spec) -> QPushButton:
        label, role, action, name, tip = spec
        key = QPushButton(label)
        key.setObjectName("key")
        key.setProperty("role", role)
        key.setFocusPolicy(Qt.NoFocus)            # the sum keeps the keyboard
        key.setAccessibleName(name)
        key.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        if tip:
            key.setToolTip(tip)
        if action == "@back":
            key.setIcon(icon("ph.backspace", color=theme.LABEL))
            key.setIconSize(QSize(24, 24))
        key.clicked.connect(lambda _=False, a=action: self.press(a))
        self.keys[name] = key
        return key

    def _build_keys(self) -> QGridLayout:
        grid = QGridLayout()
        grid.setSpacing(8)
        grid.setContentsMargins(0, 2, 0, 0)
        for c, spec in enumerate(_MEMORY_ROW):
            key = self._make_key(spec)
            key.setFixedHeight(30)
            grid.addWidget(key, 0, c)
        for r, row in enumerate(_KEY_ROWS, start=1):
            for c, spec in enumerate(row):
                key = self._make_key(spec)
                key.setFixedHeight(52)
                grid.addWidget(key, r, c)
        equals = self._make_key(("=", "equals", "@equals", "Equals", "Work it out (Enter)"))
        equals.setFixedHeight(56)
        grid.addWidget(equals, len(_KEY_ROWS) + 1, 0, 1, 4)
        return grid

    # ------------------------------------------------------------ numbers
    def shown(self, value: Fraction) -> str:
        return format_number(value, group=self.settings["group_digits"])

    def _remember_exact(self, value: Fraction) -> None:
        """If the display can't show `value` in full, note what its shown form stands for."""
        if not shown_exactly(value):
            self._exact[plain_number(abs(value))] = abs(value)

    def _work_out(self, text: str) -> Fraction:
        return evaluate(text, self._exact)

    # ------------------------------------------------------------ the keys
    def press(self, action: str) -> None:
        if action == "@equals":
            self.equals()
        elif action == "@clear":
            self.clear()
        elif action == "@back":
            self.entry.backspace_key()
        elif action == "@mc":
            self._set_memory(None)
            self._say("Memory emptied.")
        elif action == "@mr":
            if self.tape.memory is None:
                self._say("The memory is empty.")
            else:
                self._remember_exact(self.tape.memory)
                self._insert_number(self.tape.memory)
        elif action in ("@m+", "@m-"):
            value = self._current_value()
            if value is not None:
                base = self.tape.memory or Fraction(0)
                self._set_memory(base + value if action == "@m+" else base - value)
                self._say(f"Memory: {self.shown(self.tape.memory)}")
        else:
            self.entry.type_text(action)
        self.entry.setFocus()

    def _insert_number(self, value: Fraction) -> None:
        text = self.shown(value)
        if value < 0 and not self.entry.fresh and self.entry.text().strip():
            text = f"({text})"                   # 5 × −3 reads better, and stays right, as 5 × (−3)
        if self.entry.fresh and not self.entry.hasSelectedText():
            self.entry.clear()
        self.entry.fresh = False
        self.entry.insert(text)
        self.entry.textEdited.emit(self.entry.text())

    def _current_value(self) -> Fraction | None:
        """The value of what is in the sum right now, or None after showing why not."""
        text = self.entry.text().strip()
        if not text:
            self._say("Type a number first.")
            return None
        try:
            return self._work_out(text)
        except CalcError as err:
            self._show_error(err)
            return None

    def clear(self) -> None:
        self.entry.clear()
        self.entry.fresh = False
        self.above.setText("")
        self._say("")

    def equals(self) -> None:
        text = self.entry.text().strip()
        if not text:
            return
        try:
            value = self._work_out(text)
        except CalcError as err:
            self._show_error(err)
            return
        self._last_value = value
        self._remember_exact(value)
        expr = prettify(text)
        if _is_sum(text) and not self.entry.fresh:
            line = store.Line(expr, value)
            self.tape.lines.append(line)
            del self.tape.lines[:-store.HISTORY_LIMIT]
            self._add_row(line)
            self._refresh_tape_empty()
            self._save_tape()
            self.above.setText(_elide(expr, 44) + " =")
            self.above.setToolTip(expr)
        self.entry.show_result(self.shown(value))
        self._say(self._note_for(value))
        QTimer.singleShot(0, self._scroll_to_end)

    def _note_for(self, value: Fraction) -> str:
        frac = as_fraction_text(value)
        if frac:
            return f"= {frac} exactly"
        if not shown_exactly(value):
            return "rounded to 16 digits for the display"
        return ""

    def _on_text(self, text: str) -> None:
        if self.entry.fresh:
            return
        self.above.setText("")
        self.above.setToolTip("")
        preview = ""
        stripped = text.strip()
        if _is_sum(stripped):
            try:
                preview = "= " + self.shown(self._work_out(stripped))
            except CalcError:
                preview = ""
        self._say(preview)

    def _say(self, text: str, error: bool = False) -> None:
        self.below.setProperty("state", "error" if error else "")
        self.below.style().unpolish(self.below)
        self.below.style().polish(self.below)
        self.below.setText(text)
        self.below.setToolTip(text if error else "")

    def _show_error(self, err: CalcError) -> None:
        self._say(err.message, error=True)
        if err.pos is not None:
            lead = len(self.entry.text()) - len(self.entry.text().lstrip())
            self.entry.setCursorPosition(min(len(self.entry.text()), err.pos + lead))

    # ------------------------------------------------------------ memory
    def _set_memory(self, value: Fraction | None) -> None:
        self.tape.memory = value
        self._refresh_memory()
        self._save_tape()

    def _refresh_memory(self) -> None:
        has = self.tape.memory is not None
        self.memory_label.setVisible(has)
        self.memory_label.setToolTip(f"Memory: {self.shown(self.tape.memory)}" if has else "")

    # ------------------------------------------------------------ the tape
    def _add_row(self, line: store.Line) -> None:
        row = QWidget()
        row.setObjectName("tapeBody")
        col = QHBoxLayout(row)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        col.addStretch(1)
        shown = self.shown(line.value)
        expr = QPushButton(_elide(line.expr, max(12, 34 - len(shown))) + " =")
        expr.setObjectName("tapeExpr")
        expr.setToolTip(f"Put this sum back:  {line.expr}")
        expr.setAccessibleName(f"Reuse sum {line.expr}")
        result = QPushButton(shown)
        result.setObjectName("tapeResult")
        result.setToolTip("Use this result")
        result.setAccessibleName(f"Reuse result {self.shown(line.value)}")
        for b in (expr, result):
            b.setFocusPolicy(Qt.NoFocus)
            b.setCursor(Qt.PointingHandCursor)
            b.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        expr.clicked.connect(lambda _=False, ln=line: self.reuse_expression(ln))
        result.clicked.connect(lambda _=False, ln=line: self.reuse_result(ln))
        col.addWidget(expr)
        col.addWidget(result)
        row.line, row.result_button = line, result
        self.tape_layout.insertWidget(self.tape_layout.count() - 1, row)
        self.tape_rows.append(row)
        while len(self.tape_rows) > store.HISTORY_LIMIT:
            old = self.tape_rows.pop(0)
            self.tape_layout.removeWidget(old)
            old.deleteLater()

    def reuse_expression(self, line: store.Line) -> None:
        self.entry.setText(line.expr)
        self.entry.fresh = False
        self.entry.textEdited.emit(line.expr)
        self.entry.setFocus()

    def reuse_result(self, line: store.Line) -> None:
        self._remember_exact(line.value)
        self._insert_number(line.value)
        self.entry.setFocus()

    def _refresh_tape_empty(self) -> None:
        empty = not self.tape_rows
        self.tape_empty.setVisible(empty)
        # with lines on the tape, only the top stretch stays, so the newest sits by the display
        self.tape_layout.setStretch(self.tape_layout.count() - 1, 1 if empty else 0)

    def _scroll_to(self, value: int) -> None:
        self.tape_area.verticalScrollBar().setValue(value)

    def _scroll_to_end(self) -> None:
        bar = self.tape_area.verticalScrollBar()
        bar.setValue(bar.maximum())

    def clear_history(self) -> None:
        self.tape.lines.clear()
        for row in self.tape_rows:
            self.tape_layout.removeWidget(row)
            row.deleteLater()
        self.tape_rows.clear()
        self._refresh_tape_empty()
        if self.tape.memory is None:
            store.forget_tape()
        else:
            self._save_tape()
        self._say("History cleared.")

    def _save_tape(self) -> None:
        if self.settings["keep_history"]:
            store.save_tape(self.tape)

    # ------------------------------------------------------------ menu actions
    def copy_result(self) -> None:
        text = self.entry.text().strip()
        if not text:
            return
        try:
            value = self._work_out(text)
        except CalcError as err:
            self._show_error(err)
            return
        QApplication.clipboard().setText(plain_number(value))
        self._say("Copied.")

    def _set_grouping(self, on: bool) -> None:
        self.settings["group_digits"] = bool(on)
        store.save_settings(self.settings)
        for row in self.tape_rows:
            row.result_button.setText(self.shown(row.line.value))
        if self.entry.fresh and self._last_value is not None:
            self.entry.show_result(self.shown(self._last_value))
        self._refresh_memory()

    def _set_keep_history(self, on: bool) -> None:
        self.settings["keep_history"] = bool(on)
        store.save_settings(self.settings)
        if on:
            store.save_tape(self.tape)
            self._say("History will be kept on this computer.")
        else:
            store.forget_tape()
            self._say("History file removed. Nothing is kept after you close.")

    def show_about(self) -> None:
        AboutDialog(self).exec()
        self.entry.setFocus()

    def closeEvent(self, event) -> None:
        self.settings["geometry"] = bytes(self.saveGeometry().toHex()).decode("ascii")
        store.save_settings(self.settings)
        self._save_tape()
        super().closeEvent(event)


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"About {APP_NAME}")
        col = QVBoxLayout(self)
        col.setContentsMargins(22, 20, 22, 18)
        col.setSpacing(8)
        art = QLabel()
        pix = QPixmap(str(theme.ASSETS / "icons" / "phosphor-calculator-128.png"))
        if not pix.isNull():
            art.setPixmap(pix.scaled(96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        art.setAlignment(Qt.AlignCenter)
        col.addWidget(art)
        for text, name in (
            (APP_NAME, "aboutTitle"),
            (f"Version {__version__}", "aboutDim"),
            ("Every answer is worked out exactly, on this computer.\n"
             "No network code, no telemetry, no update checks.", "aboutText"),
            ("Copyright \u00a9 2026 Dennis Godowsky (Cate-Tech)\n"
             "Free software under the GNU General Public License,\n"
             "version 3 or later. It comes with no warranty.\n"
             "The names and the icon are trademarks: see TRADEMARKS.md.", "aboutDim"),
            ("Built on Qt for Python (LGPL-3.0), QtAwesome and Phosphor Icons (MIT)\n"
             "and the Inter typeface (SIL OFL 1.1). See THIRD-PARTY.md.", "aboutDim"),
        ):
            label = QLabel(text)
            label.setObjectName(name)
            label.setAlignment(Qt.AlignCenter)
            col.addWidget(label)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(close)
        row.addStretch(1)
        col.addSpacing(6)
        col.addLayout(row)
