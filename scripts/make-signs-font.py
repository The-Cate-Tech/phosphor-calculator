#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Make PhosphorSigns-Regular.ttf: the two signs P-Calc uses that Inter doesn't have.

    python scripts/make-signs-font.py        (needs fontTools)

ℯ (the number e) is Inter's own e, slanted; ∛ is Inter's √ with a small 3. Without this
they would come from whatever font the desktop has, or show as empty boxes. The result is a
derivative of Inter, so it is under the SIL Open Font License 1.1 too, under its own name.
"""

from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

FONTS = Path(__file__).resolve().parent.parent / "src" / "phosphor_calculator" / "assets" / "fonts"


def main() -> None:
    inter = TTFont(FONTS / "Inter-Regular.ttf")
    gs, cmap = inter.getGlyphSet(), inter.getBestCmap()
    e, root, three = cmap[ord("e")], cmap[0x221A], cmap[ord("3")]

    def draw(pen, name, matrix):
        rec = DecomposingRecordingPen(gs)
        gs[name].draw(rec)
        rec.replay(TransformPen(pen, matrix))
    p1 = TTGlyphPen(None)
    draw(p1, e, (1, 0, 0.21, 1, -60, 0))
    p2 = TTGlyphPen(None)
    draw(p2, root, (1, 0, 0, 1, 260, 0))
    draw(p2, three, (0.5, 0, 0, 0.5, 60, 1000))
    empty = TTGlyphPen(None).glyph()
    fb = FontBuilder(inter["head"].unitsPerEm, isTTF=True)
    fb.setupGlyphOrder([".notdef", "euler", "cuberoot"])
    fb.setupCharacterMap({0x212F: "euler", 0x221B: "cuberoot"})
    glyf = {".notdef": empty, "euler": p1.glyph(), "cuberoot": p2.glyph()}
    fb.setupGlyf(glyf)
    fb.setupHorizontalMetrics({".notdef": (1000, 0), "euler": (gs[e].width, 0), "cuberoot": (gs[root].width + 260, 0)})
    fb.setupHorizontalHeader(ascent=inter["hhea"].ascent, descent=inter["hhea"].descent)
    fb.setupNameTable({"familyName": "Phosphor Signs", "styleName": "Regular", "version": "Version 1.000",
                       "copyright": "Copyright 2016 The Inter Project Authors (https://github.com/rsms/inter); "
                                    "changes copyright 2026 Dennis Godowsky",
                       "licenseDescription": "SIL Open Font License 1.1", "licenseInfoURL": "https://openfontlicense.org"})
    fb.setupOS2(sTypoAscender=inter["OS/2"].sTypoAscender, sTypoDescender=inter["OS/2"].sTypoDescender,
                usWinAscent=inter["OS/2"].usWinAscent, usWinDescent=inter["OS/2"].usWinDescent,
                fsType=0)      # free to embed anywhere, as the OFL says
    fb.setupPost()
    fb.font["head"].created = fb.font["head"].modified = 3880000000      # the same file every time
    fb.font.recalcTimestamp = False
    fb.save(FONTS / "PhosphorSigns-Regular.ttf")


if __name__ == "__main__":
    main()
