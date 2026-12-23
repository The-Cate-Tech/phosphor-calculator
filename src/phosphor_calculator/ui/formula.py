# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Drawing written maths (phosphor_math.markup) with real fraction bars, powers and roots.

Used for the screen and for the PDF, with the same code, so what is saved is what was seen.
"""

from __future__ import annotations

from PySide6.QtCore import QBuffer, QIODevice, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter, QPainterPath, QPen

from . import theme

SMALLEST = 9.0


def font(px: float, bold: bool = False) -> QFont:
    f = QFont()
    f.setFamilies(theme.FAMILIES)
    f.setPixelSize(max(1, round(px)))
    f.setWeight(QFont.DemiBold if bold else QFont.Normal)
    return f


class Box:
    """A piece of maths with a size: `up` above the writing line, `down` below it."""

    def __init__(self, m, px: float):
        self.px = px
        self.kind = "text" if isinstance(m, str) else m[0]
        fm = QFontMetricsF(font(px))
        self.kids: list[Box] = []
        self.axis = fm.xHeight() / 2 + px * 0.05         # where a fraction bar sits
        small = max(SMALLEST, px * 0.86)
        if self.kind == "text":
            self.text = m
            self.w, self.up, self.down = fm.horizontalAdvance(m), fm.capHeight() * 1.08, px * 0.12
            if any(c in "()|gjpqy,√∫" for c in m):
                self.down = px * 0.24
        elif self.kind == "row":
            self.kids = [Box(k, px) for k in m[1:]]
            self.w = sum(k.w for k in self.kids)
            self.up = max((k.up for k in self.kids), default=px)
            self.down = max((k.down for k in self.kids), default=0)
        elif self.kind == "frac":
            self.kids = [Box(m[1], small), Box(m[2], small)]
            self.pad = px * 0.16
            self.w = max(k.w for k in self.kids) + 2 * self.pad + px * 0.16
            self.up = self.axis + self.pad + self.kids[0].up + self.kids[0].down
            self.down = self.pad + self.kids[1].up + self.kids[1].down - self.axis
        elif self.kind == "sup":
            self.kids = [Box(m[1], px), Box(m[2], max(SMALLEST, px * 0.68))]
            base, exp = self.kids
            self.lift = max(base.up - exp.up * 0.45, px * 0.36 + exp.down)
            self.w = base.w + exp.w + px * 0.05
            self.up, self.down = max(base.up, self.lift + exp.up), base.down
        elif self.kind == "sqrt":
            self.kids = [Box(m[1], px)]
            self.hook = px * 0.62
            self.w = self.hook + self.kids[0].w + px * 0.14
            self.up, self.down = self.kids[0].up + px * 0.2, self.kids[0].down + px * 0.02
        else:                                            # paren
            self.kids = [Box(m[1], px)]
            k = self.kids[0]
            self.tall = k.up + k.down > px * 1.35
            self.edge = px * 0.36
            self.w = k.w + 2 * self.edge
            self.up, self.down = k.up + px * 0.06, k.down + px * 0.06

    @property
    def h(self) -> float:
        return self.up + self.down

    def draw(self, p: QPainter, x: float, y: float) -> None:
        """Draw with the left end of the writing line at (x, y), in the painter's pen colour."""
        px = self.px
        if self.kind == "text":
            p.setFont(font(px))
            p.drawText(QPointF(x, y), self.text)
        elif self.kind == "row":
            for k in self.kids:
                k.draw(p, x, y)
                x += k.w
        elif self.kind == "frac":
            top, bottom = self.kids
            bar = y - self.axis
            self._line(p, [(x + px * 0.08, bar), (x + self.w - px * 0.08, bar)], px * 0.065)
            top.draw(p, x + (self.w - top.w) / 2, bar - self.pad - top.down)
            bottom.draw(p, x + (self.w - bottom.w) / 2, bar + self.pad + bottom.up)
        elif self.kind == "sup":
            base, exp = self.kids
            base.draw(p, x, y)
            exp.draw(p, x + base.w + px * 0.04, y - self.lift)
        elif self.kind == "sqrt":
            k = self.kids[0]
            top, low = y - k.up - px * 0.12, y + k.down - px * 0.04
            s = self.hook
            self._line(p, [(x + s * 0.06, y - px * 0.26), (x + s * 0.22, y - px * 0.34), (x + s * 0.48, low),
                           (x + s * 0.88, top), (x + self.w - px * 0.02, top)], px * 0.065)
            k.draw(p, x + s, y)
        else:
            k = self.kids[0]
            k.draw(p, x + self.edge, y)
            t, b, e = y - self.up, y + self.down, self.edge
            for side in (0, 1):
                x0 = x + e * 0.78 if not side else x + self.w - e * 0.78
                bow = -e * 0.5 if not side else e * 0.5
                path = QPainterPath(QPointF(x0, t))
                path.cubicTo(QPointF(x0 + bow, t + (b - t) * 0.28), QPointF(x0 + bow, t + (b - t) * 0.72), QPointF(x0, b))
                self._pen(p, px * 0.075, path)

    def _line(self, p, points, width) -> None:
        path = QPainterPath(QPointF(*points[0]))
        for q in points[1:]:
            path.lineTo(QPointF(*q))
        self._pen(p, width, path)

    @staticmethod
    def _pen(p, width, path) -> None:
        p.save()
        p.setPen(QPen(p.pen().color(), max(1.0, width), Qt.SolidLine, Qt.FlatCap, Qt.MiterJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.restore()


def fitted(m, px: float, width: float) -> Box:
    """The maths at `px`, or smaller when it would be wider than `width`."""
    box = Box(m, px)
    while box.w > width and px > SMALLEST:
        px = max(SMALLEST, px * min(0.95, width / box.w))
        box = Box(m, px)
    return box


def picture(m, points: float) -> tuple[bytes, float, float]:
    """The maths in black on nothing, as a PNG at 300 dots per inch, and its size in points."""
    zoom = 300 / 72
    box = Box(m, points * zoom)
    edge = 2 * zoom
    image = QImage(int(box.w + 2 * edge) + 1, int(box.h + 2 * edge) + 1, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QColor("#000000"))
    box.draw(p, edge, edge + box.up)
    p.end()
    buffer = QBuffer()
    buffer.open(QIODevice.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data()), image.width() / zoom, image.height() / zoom
