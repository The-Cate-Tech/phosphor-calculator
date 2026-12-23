# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""A worked solution laid out as blocks: on the screen, and page by page in a PDF."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QMarginsF, QRectF, QSizeF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QPageSize, QPainter, QPdfWriter
from PySide6.QtWidgets import QSizePolicy, QWidget

from phosphor_math.steps.core import LEVEL_STEPS, Solution

from .. import APP_NAME, CREDIT, __version__
from . import theme
from .formula import fitted, font

_WRAP = Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap


@dataclass
class Colours:
    text: str
    dim: str
    strong: str
    answer: str
    line: str


SCREEN = Colours(theme.LABEL, theme.DIM, theme.HOVER_FG, theme.GREEN, theme.PANEL_EDGE)
PAPER = Colours("#1b1f27", "#5b6372", "#000000", "#000000", "#c4c9d4")


@dataclass
class Block:
    kind: str                 # "text", "math", "gap", "rule"
    what: object = ""
    px: float = 14
    colour: str = ""
    indent: float = 0
    bold: bool = False
    keep: bool = False        # stay on the same page as the next block


def blocks(sol: Solution, c: Colours) -> list[Block]:
    out = [Block("text", "Problem", 12, c.dim, keep=True), Block("math", sol.read, 21, c.strong)]
    if sol.level != LEVEL_STEPS and sol.message:
        out += [Block("gap", px=6), Block("text", sol.message, 13, c.dim)]
    if sol.steps:
        out += [Block("gap", px=4), Block("rule", colour=c.line)]
    for i, s in enumerate(sol.steps, 1):
        out += [Block("text", f"{i}.  {s.note}", 13, c.text, keep=True), Block("math", s.math, 19, c.strong, 22), Block("gap", px=3)]
    out += [Block("rule", colour=c.line), Block("text", "Answer", 12, c.dim, keep=True),
            Block("math", sol.answer, 23, c.answer, keep=bool(sol.close))]
    if sol.close:
        out.append(Block("text", sol.close, 14, c.dim))
    if sol.level == LEVEL_STEPS and sol.message:
        out.append(Block("text", sol.message, 13, c.dim))
    if sol.check:
        out += [Block("gap", px=6), Block("text", "Check", 12, c.dim, keep=True)]
        for s in sol.check:
            out.append(Block("text", s.note, 13, c.text, keep=bool(s.math)))
            if s.math:
                out.append(Block("math", s.math, 15, c.text, 22))
    return out


def _height(b: Block, width: float) -> float:
    if b.kind == "gap":
        return b.px
    if b.kind == "rule":
        return 17
    room = width - b.indent
    if b.kind == "math":
        return fitted(b.what, b.px, room).h + 12
    fm = QFontMetricsF(font(b.px, b.bold))
    return fm.boundingRect(QRectF(0, 0, room, 1e6), int(_WRAP), b.what).height() + 5


def _paint(p: QPainter, b: Block, y: float, width: float) -> None:
    if b.kind == "gap":
        return
    p.setPen(QColor(b.colour))
    if b.kind == "rule":
        p.fillRect(QRectF(0, y + 8, width, 1), QColor(b.colour))
    elif b.kind == "math":
        box = fitted(b.what, b.px, width - b.indent)
        box.draw(p, b.indent, y + 5 + box.up)
    else:
        p.setFont(font(b.px, b.bold))
        p.drawText(QRectF(b.indent, y, width - b.indent, 1e6), int(_WRAP), b.what)


class SolutionView(QWidget):
    """The solution on screen. Screen readers get the same words as "Copy" does."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.solution: Solution | None = None
        self._blocks: list[Block] = []
        policy = QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def show_solution(self, sol: Solution | None) -> None:
        self.solution = sol
        self._blocks = blocks(sol, SCREEN) if sol else []
        self.setAccessibleName("Worked solution")
        self.setAccessibleDescription(sol.to_text() if sol else "")
        self._fit()
        self.update()

    def _fit(self) -> None:
        self.setMinimumHeight(self.heightForWidth(max(200, self.width())))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit()

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return int(sum(_height(b, width - 8) for b in self._blocks)) + 12

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(4, 4)
        y, width = 0.0, self.width() - 8
        for b in self._blocks:
            _paint(p, b, y, width)
            y += _height(b, width)


def save_pdf(sol: Solution, path: str) -> bool:
    """Black on white, A4 or Letter by the desktop's own region, with page numbers."""
    from PySide6.QtCore import QLocale

    writer = QPdfWriter(path)
    metric = QLocale.system().measurementSystem() == QLocale.MetricSystem
    writer.setPageSize(QPageSize(QPageSize.A4 if metric else QPageSize.Letter))
    writer.setPageMargins(QMarginsF(20, 18, 20, 18))
    writer.setTitle(f"{sol.kind}: {sol.problem.strip()[:120]}")
    writer.setCreator(f"{APP_NAME} {__version__}")
    p = QPainter()
    if not p.begin(writer):
        return False
    scale = writer.resolution() / 96
    page = QSizeF(writer.width() / scale, writer.height() / scale)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(scale, scale)
    foot = 26
    number, y = 1, 0.0

    def footer():
        p.setPen(QColor(PAPER.dim))
        p.setFont(font(9))
        p.drawText(QRectF(0, page.height() - 14, page.width(), 14), int(Qt.AlignLeft), f"{APP_NAME} {__version__}  \u00b7  {CREDIT}")
        p.drawText(QRectF(0, page.height() - 14, page.width(), 14), int(Qt.AlignRight), str(number))
    todo = [Block("text", sol.kind, 20, PAPER.strong, bold=True), Block("gap", px=8), *blocks(sol, PAPER)]
    ok = True
    i = 0
    while i < len(todo):
        j = i
        while todo[j].keep and j + 1 < len(todo):
            j += 1
        group = todo[i:j + 1]
        need = sum(_height(b, page.width()) for b in group)
        if y and y + need > page.height() - foot:
            footer()
            ok = writer.newPage() and ok
            number, y = number + 1, 0.0
        for b in group:
            _paint(p, b, y, page.width())
            y += _height(b, page.width())
        i = j + 1
    footer()
    return p.end() and ok
