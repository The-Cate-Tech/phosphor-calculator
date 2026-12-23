# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The calculator's window: the tape, the display and the keys. Nothing else is on show
until the arrow beside the keys is pressed; then the scientific keys are too.

Every number comes from `phosphor_math`; this file only arranges and displays.
"""

from __future__ import annotations

import re
from fractions import Fraction

from PySide6.QtCore import QByteArray, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QFont, QFontMetricsF, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QMenu, QPushButton,
    QScrollArea, QSizePolicy, QToolButton, QVBoxLayout, QWidget,
)

from phosphor_math import (
    CalcError, Result, as_fraction_text, evaluate_scientific, format_number, plain_number, shown_exactly,
)

from .. import APP_NAME, CREDIT, __version__, store
from . import theme
from .entry import CUBE_ROOT, DIVIDE, EULER, MINUS, PI, ROOT, TIMES, Entry, prettify
from .formula import font
from .icons import icon

_LONE_NUMBER = re.compile(r"[+\-\u2212\s]*[\d.,]+(?:[eE][+\-\u2212]?\d+)?\s*")
_ANGLES = re.compile(r"sin|cos|tan", re.I)
PANEL_WIDTH = 300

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


_INVERSE = "\u207b\u00b9"
_SCI_ROWS = [
    [("x\u00b2", "\u00b2", "Squared", "The number before it, times itself"),
     ("x\u02b8", "^", "To the power", "2^10 = 1,024"),
     (ROOT, ROOT + "(", "Square root", ""), (CUBE_ROOT, CUBE_ROOT + "(", "Cube root", "")],
    [("sin", "sin(", "Sine", ""), ("cos", "cos(", "Cosine", ""), ("tan", "tan(", "Tangent", ""),
     (PI, PI, "Pi", "3.14159\u2026")],
    [("sin" + _INVERSE, "asin(", "Inverse sine", "The angle whose sine this is"),
     ("cos" + _INVERSE, "acos(", "Inverse cosine", "The angle whose cosine this is"),
     ("tan" + _INVERSE, "atan(", "Inverse tangent", "The angle whose tangent this is"),
     (EULER, EULER, "The number e", "2.71828\u2026")],
    [("ln", "ln(", "Natural logarithm", "Log to the base \u212f"), ("log", "log(", "Logarithm", "Log to the base 10"),
     ("10\u02e3", "10^", "Ten to the power", ""), (EULER + "\u02e3", EULER + "^", "e to the power", "")],
    [("n!", "!", "Factorial", "5! = 5 \u00d7 4 \u00d7 3 \u00d7 2 \u00d7 1"), ("|x|", "|", "Absolute value", "Type | on both sides: |3 \u2212 10| = 7"),
     ("1/x", "^(" + MINUS + "1)", "One divided by this", "4^(\u22121) = 0.25"), ("Ans", "@ans", "Last answer", "Put the last answer into the sum")],
]


def _is_sum(text: str) -> bool:
    """True for something to work out (2 + 2, √9), False for a lone number (−5, 1,000, 1e+21)."""
    return bool(text.strip()) and not _LONE_NUMBER.fullmatch(text)


def _elide(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit // 2 - 1] + " \u2026 " + text[-(limit // 2 - 2):]


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.settings = store.load_settings()
        self.tape = store.load_tape() if self.settings["keep_history"] else store.Tape()
        self._exact: dict[str, Fraction] = {}   # a number as shown -> the exact value behind it (D7)
        self._close: set[str] = set()           # the ones among them that are 50-digit values (D24)
        self._last: Result | None = None
        self.link = None                        # the Phosphor link, made when it is first switched on
        self.solve_window = None
        self.keys: dict[str, QPushButton] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 8, 12, 5)
        root.setSpacing(8)
        root.addLayout(self._build_bar())
        root.addWidget(self._build_tape(), 1)
        root.addWidget(self._build_display())
        lower = QHBoxLayout()
        lower.setSpacing(6)
        lower.addLayout(self._build_keys(), 1)
        lower.addWidget(self._build_arrow())
        self.panel = self._build_panel()
        lower.addWidget(self.panel)
        root.addLayout(lower)
        self.credit = QLabel(f"{APP_NAME} {__version__}  \u00b7  {CREDIT}")
        self.credit.setObjectName("credit")
        self.credit.setAlignment(Qt.AlignCenter)
        self.credit.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        root.addWidget(self.credit)

        for line in self.tape.lines:
            self._remember_exact(line.value, line.exact)
            self._add_row(line)
        self._refresh_memory()
        self._refresh_tape_empty()

        QShortcut(QKeySequence("Ctrl+T"), self, activated=self.toggle_scientific)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.open_solver)
        self.resize(376, 700)
        on = self.settings["scientific_open"]
        self._show_scientific(on, resize=on and not self.settings["geometry"])
        if self.settings["geometry"]:
            self.restoreGeometry(QByteArray.fromHex(self.settings["geometry"].encode("ascii", "ignore")))
        if self.settings["phosphor_link"]:
            QTimer.singleShot(0, lambda: self._set_link(True, quiet=True))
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
        self.addAction(act)                      # so the shortcut works with the menu closed
        menu.addAction(act)
        menu.addAction(QAction(icon("ph.clipboard-text"), "Paste", self, triggered=lambda: self.entry.paste_clean()))
        menu.addSeparator()
        act = QAction(icon("ph.list-numbers"), "Solve with steps\u2026", self, triggered=self.open_solver)
        act.setToolTip("Ctrl+Enter")
        menu.addAction(act)
        self.act_sci = QAction("Scientific keys", self, checkable=True)
        self.act_sci.triggered.connect(lambda _on: self.toggle_scientific())
        menu.addAction(self.act_sci)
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
        self.act_link = QAction("Let Phosphor use P-Calc", self, checkable=True)
        self.act_link.setChecked(self.settings["phosphor_link"])
        self.act_link.triggered.connect(self._set_link)
        menu.addAction(self.act_link)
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
        digits = QFont(self.entry.font())
        try:   # digits of equal width, so a number doesn't jitter as it grows (Qt 6.7+)
            digits.setFeature(QFont.Tag("tnum"), 1)
            self.entry.setFont(digits)
        except (AttributeError, TypeError):
            pass
        self.entry.setPlaceholderText("0")
        self.entry.submitted.connect(self.equals)
        self.entry.escaped.connect(self.clear)
        self.entry.copy_wanted.connect(self.copy_result)
        self.entry.textChanged.connect(self._on_text)
        self.below = QLabel("")
        self.below.setObjectName("below")
        self.below.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.below.setMinimumHeight(20)
        self.below.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        for label in (self.above, self.below):
            label.setTextFormat(Qt.PlainText)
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

    def _build_arrow(self) -> QToolButton:
        """The one arrow that opens and closes the scientific keys (D10)."""
        self.arrow = QToolButton()
        self.arrow.setObjectName("arrow")
        self.arrow.setIconSize(QSize(14, 14))
        self.arrow.setFixedWidth(18)
        self.arrow.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self.arrow.setFocusPolicy(Qt.NoFocus)
        self.arrow.setCursor(Qt.PointingHandCursor)
        self.arrow.clicked.connect(self.toggle_scientific)
        return self.arrow

    def _build_panel(self) -> QWidget:
        panel = QWidget()
        panel.setMinimumWidth(PANEL_WIDTH - 40)
        grid = QGridLayout(panel)
        grid.setSpacing(8)
        grid.setContentsMargins(0, 2, 0, 0)
        self.angle = QButtonGroup(self)
        for c, (label, tip) in enumerate((("Deg", "Angles in degrees: a full turn is 360"),
                                          ("Rad", "Angles in radians: a full turn is 2\u03c0"))):
            b = QPushButton(label)
            b.setObjectName("angle")
            b.setCheckable(True)
            b.setChecked(self.settings["degrees"] is (c == 0))
            b.setFixedHeight(30)
            b.setFocusPolicy(Qt.NoFocus)
            b.setToolTip(tip)
            b.setAccessibleName({"Deg": "Degrees", "Rad": "Radians"}[label])
            self.angle.addButton(b, c)
            grid.addWidget(b, 0, c * 2, 1, 2)
        self.angle.idClicked.connect(lambda i: self._set_degrees(i == 0))
        for r, row in enumerate(_SCI_ROWS, start=1):
            for c, (label, action, name, tip) in enumerate(row):
                key = self._make_key((label, "sci", action, name, tip))
                key.setFixedHeight(52)
                grid.addWidget(key, r, c)
        steps = self._make_key(("Solve with steps", "steps", "@steps", "Solve with steps",
                                "Show the working for this sum, or type an equation (Ctrl+Enter)"))
        steps.setFixedHeight(56)
        grid.addWidget(steps, len(_SCI_ROWS) + 1, 0, 1, 4)
        return panel

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        text, room = self.credit.text(), self.width() - 26
        px = next((n for n in (10, 9, 8) if QFontMetricsF(font(n)).horizontalAdvance(text) <= room), 7)
        self.credit.setStyleSheet(f"font-size: {px}px;")       # the whole line, however narrow the window

    def toggle_scientific(self) -> None:
        self._show_scientific(not self.settings["scientific_open"])
        store.save_settings(self.settings)
        self.entry.setFocus()

    def _show_scientific(self, on: bool, resize: bool = True) -> None:
        self.settings["scientific_open"] = on
        self.entry.scientific = on
        self.act_sci.setChecked(on)
        self.panel.setVisible(on)
        self.arrow.setIcon(icon("ph.caret-left" if on else "ph.caret-right", color=theme.DIM))
        words = "Hide the scientific keys" if on else "Show the scientific keys"
        self.arrow.setToolTip(f"{words} (Ctrl+T)")
        self.arrow.setAccessibleName(words)
        width = self.width() + (PANEL_WIDTH if on else -PANEL_WIDTH)
        self.setMinimumSize(620 if on else 336, 570)           # this can widen the window by itself
        if resize and not (self.isMaximized() or self.isFullScreen()):
            self.resize(max(self.minimumWidth(), width), self.height())

    def _set_degrees(self, on: bool) -> None:
        self.settings["degrees"] = on
        self.angle.button(0 if on else 1).setChecked(True)
        store.save_settings(self.settings)
        self._on_text(self.entry.text())
        self.entry.setFocus()

    # ------------------------------------------------------------ numbers
    def shown(self, value: Fraction) -> str:
        return format_number(value, group=self.settings["group_digits"])

    def _remember_exact(self, value: Fraction, exact: bool = True) -> None:
        """If the display can't show `value` in full, note what its shown form stands for."""
        if shown_exactly(value):
            return
        key = plain_number(abs(value))
        self._exact[key] = abs(value)
        if exact:
            self._close.discard(key)
        else:
            self._close.add(key)

    def _work_out(self, text: str) -> tuple[Result, str]:
        """The answer, and the sum as it was worked out: brackets left open at the end are
        closed, as every phone does (D30)."""
        for _ in range(20):
            try:
                return evaluate_scientific(text, self._exact, self.settings["degrees"], self._close), text
            except CalcError as err:
                if "missing its closing" not in err.message:
                    raise
                text += ")"
        return evaluate_scientific(text, self._exact, self.settings["degrees"], self._close), text

    # ------------------------------------------------------------ the keys
    def press(self, action: str) -> None:
        if action == "@equals":
            self.equals()
        elif action == "@clear":
            self.clear()
        elif action == "@back":
            self.entry.backspace_key()
        elif action == "@steps":
            self.open_solver()
            return
        elif action == "@ans":
            if self._last is None:
                self._say("There is no last answer yet.")
            else:
                self._remember_exact(self._last.value, self._last.exact)
                self.entry.insert_value(self.shown(self._last.value))
        elif action == "@mc":
            self._set_memory(None)
            self._say("Memory emptied.")
        elif action == "@mr":
            if self.tape.memory is None:
                self._say("The memory is empty.")
            else:
                self._remember_exact(self.tape.memory, self.tape.memory_exact)
                self.entry.insert_value(self.shown(self.tape.memory))
        elif action in ("@m+", "@m-"):
            result = self._current_value()
            if result is not None:
                base, value = self.tape.memory or Fraction(0), result.value
                self._set_memory(base + value if action == "@m+" else base - value,
                                 result.exact and (self.tape.memory is None or self.tape.memory_exact))
                self._say(f"Memory: {self.shown(self.tape.memory)}")
        else:
            self.entry.type_text(action)
        self.entry.setFocus()

    def _current_value(self) -> Result | None:
        """The value of what is in the sum right now, or None after showing why not."""
        text = self.entry.text().strip()
        if not text:
            self._say("Type a number first.")
            return None
        try:
            return self._work_out(text)[0]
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
            result, text = self._work_out(text)
        except CalcError as err:
            self._show_error(err)
            return
        value = result.value
        self._last = result
        self._remember_exact(value, result.exact)
        expr = prettify(text)
        if _is_sum(text) and not self.entry.fresh:
            line = store.Line(expr, value, result.exact, bool(_ANGLES.search(expr)) and not self.settings["degrees"])
            self.tape.lines.append(line)
            del self.tape.lines[:-store.HISTORY_LIMIT]
            self._add_row(line)
            self._refresh_tape_empty()
            self._save_tape()
            self.above.setText(_elide(expr, 40) + (" =" if result.exact else " \u2248"))
            self.above.setToolTip(expr)
        self.entry.show_result(self.shown(value))
        self._say(self._note_for(result))
        QTimer.singleShot(0, self._scroll_to_end)

    def _note_for(self, result: Result) -> str:
        value = result.value
        if not result.exact:
            return "\u2248 worked to 50 digits, shown to 16"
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
        preview, stale = "", self.below.property("state") == "error"
        stripped = text.strip()
        if _is_sum(stripped):
            try:
                result, _ = self._work_out(stripped)
                preview = ("= " if result.exact else "\u2248 ") + self.shown(result.value)
            except CalcError:
                preview = ""
        if preview or stale or self.below.text():
            self._say(preview)

    def _say(self, text: str, error: bool = False) -> None:
        self.below.setProperty("state", "error" if error else "")
        self.below.style().unpolish(self.below)
        self.below.style().polish(self.below)
        self.below.setWordWrap(error)            # a reason can take two lines; an answer takes one
        self.below.setText(text)
        self.below.setToolTip(text if error else "")

    def _show_error(self, err: CalcError) -> None:
        self._say(err.message, error=True)
        if err.pos is not None:
            lead = len(self.entry.text()) - len(self.entry.text().lstrip())
            self.entry.setCursorPosition(min(len(self.entry.text()), err.pos + lead))

    # ------------------------------------------------------------ memory
    def _set_memory(self, value: Fraction | None, exact: bool = True) -> None:
        self.tape.memory, self.tape.memory_exact = value, exact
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
        unit = " rad" if line.radians else ""
        expr = QPushButton(_elide(line.expr, max(12, 32 - len(shown) - len(unit))) + unit + (" =" if line.exact else " \u2248"))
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
        if _ANGLES.search(line.expr) and line.radians is self.settings["degrees"]:
            self._set_degrees(not line.radians)      # the same sum must give the same answer
        self.entry.setText(line.expr)
        self.entry.fresh = False
        self.entry.textEdited.emit(line.expr)
        self.entry.setFocus()

    def reuse_result(self, line: store.Line) -> None:
        self._remember_exact(line.value, line.exact)
        self.entry.insert_value(self.shown(line.value))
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
            result, _ = self._work_out(text)
        except CalcError as err:
            self._show_error(err)
            return
        QApplication.clipboard().setText(plain_number(result.value))
        self._say("Copied.")

    def _set_grouping(self, on: bool) -> None:
        self.settings["group_digits"] = bool(on)
        store.save_settings(self.settings)
        for row in self.tape_rows:
            row.result_button.setText(self.shown(row.line.value))
        if self.entry.fresh and self._last is not None:
            self.entry.show_result(self.shown(self._last.value))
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

    def open_solver(self) -> None:
        """The working for the sum on the display, or an empty window to type an equation in."""
        from .solve import SolveWindow             # loaded only when asked for

        if self.solve_window is None:
            self.solve_window = SolveWindow()
        win = self.solve_window
        win.degrees = self.settings["degrees"]
        text = self.entry.text().strip()
        if self.entry.fresh and self.tape.lines:
            text = self.tape.lines[-1].expr        # an answer is showing: explain how it came about
        win.show()
        win.raise_()
        win.activateWindow()
        if _is_sum(text):
            try:
                text = self._work_out(text)[1]
            except CalcError:
                pass
            win.solve(text.replace(",", ""))
        else:
            win.input.setFocus()

    def _set_link(self, on: bool, quiet: bool = False) -> None:
        from ..link import Link

        self.link = self.link or Link()
        if on:
            why = self.link.start()
            if why:
                on = False
                self._say(why, error=True)
            elif not quiet:
                self._say("On. Phosphor can ask for sums, nothing else.")
        else:
            self.link.stop()
            if not quiet:
                self._say("Off.")
        self.act_link.setChecked(on)
        if not quiet:
            self.settings["phosphor_link"] = on
            store.save_settings(self.settings)

    def show_about(self) -> None:
        AboutDialog(self).exec()
        self.entry.setFocus()

    def closeEvent(self, event) -> None:
        self.settings["geometry"] = bytes(self.saveGeometry().toHex()).decode("ascii")
        store.save_settings(self.settings)
        self._save_tape()
        if self.link:
            self.link.stop()
        if self.solve_window:
            self.solve_window.close()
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
            (f"Version {__version__}\n{CREDIT}", "aboutDim"),
            ("Every answer is worked out exactly, on this computer.\n"
             "No network code, no telemetry, no update checks.", "aboutText"),
            ("Copyright \u00a9 2026 Dennis Godowsky (Cate-Tech)\n"
             "Free software under the GNU General Public License,\n"
             "version 3 or later. It comes with no warranty.\n"
             "The names and the icon are trademarks: see TRADEMARKS.md.", "aboutDim"),
            ("Built on Qt for Python (LGPL-3.0), QtAwesome and Phosphor Icons (MIT),\n"
             "the Inter typeface (SIL OFL 1.1), SymPy and mpmath (BSD-3-Clause). See THIRD-PARTY.md.", "aboutDim"),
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
