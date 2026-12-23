# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""A worked solution as an .odt for Phosphor Doc-Docs and LibreOffice.

Every line of maths is a real formula object (MathML with its StarMath source), so it can
be double-clicked and edited. Each also carries a picture of itself, which is what a program
without a formula editor shows instead of an empty frame (D29). OpenDocument is an open ISO standard and the
file is a zip of XML, so the standard library is all it takes (D29).
"""

from __future__ import annotations

import zipfile
from html import escape

from phosphor_math import markup as mk
from phosphor_math.steps.core import LEVEL_STEPS, Solution

from . import APP_NAME, CREDIT, __version__

_NS = ('xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
       'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
       'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
       'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
       'xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" '
       'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
       'xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:dc="http://purl.org/dc/elements/1.1/" '
       'xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0"')
_HEAD = '<?xml version="1.0" encoding="UTF-8"?>\n'
_DATE = (2026, 1, 1, 0, 0, 0)      # no clock time in the file: it would say when homework was done


class _Doc:
    def __init__(self):
        self.body: list[str] = []
        self.formulas: list[str] = []
        self.pictures: list[bytes] = []

    def text(self, s: str, style: str) -> None:
        self.body.append(f'<text:p text:style-name="{style}">{escape(s)}</text:p>')

    def math(self, m, style: str = "Formula", lead: str = "") -> None:
        words = isinstance(m, str) and not any(c.isdigit() or c in "=+\u2212" for c in m) and " " in m
        if words:                                      # "No real number works" is a sentence
            self.text(lead + m, "Answer" if style == "FormulaBig" else "Text")
            return
        n = len(self.formulas) + 1
        source = f'<semantics><mrow>{mk.to_mathml(m)}</mrow><annotation encoding="StarMath 5.0">{escape(mk.to_starmath(m))}</annotation></semantics>'
        self.formulas.append(f'{_HEAD}<math xmlns="http://www.w3.org/1998/Math/MathML" display="block">{source}</math>')
        from .ui.formula import picture

        png, w, h = picture(m, 12.0)
        self.pictures.append(png)
        alt = escape(mk.to_text(m), quote=True)
        self.body.append(
            f'<text:p text:style-name="{style}">{escape(lead)}<draw:frame draw:style-name="fr" draw:name="Formula{n}" '
            f'text:anchor-type="as-char" svg:width="{w / 72:.3f}in" svg:height="{h / 72:.3f}in" draw:z-index="0">'
            f'<draw:object xlink:href="./Object {n}" xlink:type="simple" xlink:show="embed" xlink:actuate="onLoad"/>'
            f'<draw:image xlink:href="./ObjectReplacements/Object {n}" xlink:type="simple" xlink:show="embed" xlink:actuate="onLoad"/>'
            f'<svg:desc>{alt}</svg:desc></draw:frame></text:p>')


_STYLES = '''<office:automatic-styles>
<style:style style:name="fr" style:family="graphic"><style:graphic-properties style:vertical-pos="middle" style:vertical-rel="text" draw:ole-draw-aspect="1"/></style:style>
</office:automatic-styles>'''


def _para(name, props, text) -> str:
    return (f'<style:style style:name="{name}" style:display-name="{name}" style:family="paragraph" style:parent-style-name="Standard">'
            f'<style:paragraph-properties {props}/><style:text-properties {text}/></style:style>')


def _styles() -> str:
    return (f'{_HEAD}<office:document-styles {_NS} office:version="1.3"><office:styles>'
            '<style:default-style style:family="paragraph"><style:text-properties fo:font-size="11pt" fo:font-family="Carlito"/></style:default-style>'
            '<style:style style:name="Standard" style:family="paragraph" style:class="text"/>'
            '<style:style style:name="Heading_20_1" style:display-name="Heading 1" style:family="paragraph" style:parent-style-name="Standard" '
            'style:default-outline-level="1"><style:paragraph-properties fo:margin-bottom="0.15in"/>'
            '<style:text-properties fo:font-size="18pt" fo:font-weight="bold"/></style:style>'
            + _para("Text", 'fo:margin-top="0.04in" fo:margin-bottom="0.04in"', 'fo:font-size="11pt"')
            + _para("Label", 'fo:margin-top="0.16in" fo:margin-bottom="0.03in" fo:keep-with-next="always"', 'fo:font-size="11pt" fo:font-weight="bold"')
            + _para("StepNote", 'fo:margin-top="0.1in" fo:margin-bottom="0.03in" fo:keep-with-next="always"', 'fo:font-size="11pt"')
            + _para("Formula", 'fo:margin-left="0.35in" fo:margin-bottom="0.05in"', 'fo:font-size="12pt"')
            + _para("FormulaBig", 'fo:margin-bottom="0.05in"', 'fo:font-size="12pt"')
            + _para("Answer", 'fo:margin-bottom="0.05in"', 'fo:font-size="13pt" fo:font-weight="bold"')
            + '</office:styles></office:document-styles>')


def write_odt(sol: Solution, path: str) -> None:
    """Raises OSError when the file can't be written."""
    d = _Doc()
    d.body.append(f'<text:h text:style-name="Heading_20_1" text:outline-level="1">{escape(sol.kind)}</text:h>')
    d.text("Problem", "Label")
    d.math(sol.read, "FormulaBig")
    if sol.level != LEVEL_STEPS and sol.message:
        d.text(sol.message, "Text")
    for i, s in enumerate(sol.steps, 1):
        d.text(f"{i}.  {s.note}", "StepNote")
        d.math(s.math)
    d.text("Answer", "Label")
    d.math(sol.answer, "FormulaBig")
    if sol.close:
        d.text(sol.close, "Text")
    if sol.level == LEVEL_STEPS and sol.message:
        d.text(sol.message, "Text")
    if sol.check:
        d.text("Check", "Label")
        for s in sol.check:
            if s.math:
                d.text(s.note, "StepNote")
                d.math(s.math)
            else:
                d.text(s.note, "Text")
    content = (f'{_HEAD}<office:document-content {_NS} office:version="1.3">{_STYLES}<office:body><office:text>'
               + "".join(d.body) + "</office:text></office:body></office:document-content>")
    meta = (f'{_HEAD}<office:document-meta {_NS} office:version="1.3"><office:meta>'
            f'<meta:generator>{escape(APP_NAME)}/{__version__} ({escape(CREDIT)})</meta:generator>'
            f'<dc:title>{escape(sol.kind)}</dc:title></office:meta></office:document-meta>')
    entries = ['<manifest:file-entry manifest:full-path="/" manifest:version="1.3" manifest:media-type="application/vnd.oasis.opendocument.text"/>']
    entries += [f'<manifest:file-entry manifest:full-path="{n}" manifest:media-type="text/xml"/>' for n in ("content.xml", "styles.xml", "meta.xml")]
    for n in range(1, len(d.formulas) + 1):
        entries += [f'<manifest:file-entry manifest:full-path="Object {n}/" manifest:version="1.3" manifest:media-type="application/vnd.oasis.opendocument.formula"/>',
                    f'<manifest:file-entry manifest:full-path="Object {n}/content.xml" manifest:media-type="text/xml"/>',
                    f'<manifest:file-entry manifest:full-path="ObjectReplacements/Object {n}" manifest:media-type="image/png"/>']
    manifest = (f'{_HEAD}<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.3">'
                + "".join(entries) + "</manifest:manifest>")
    with zipfile.ZipFile(path, "w") as z:
        def add(name, data, how=zipfile.ZIP_DEFLATED):
            z.writestr(zipfile.ZipInfo(name, _DATE), data, how)
        add("mimetype", "application/vnd.oasis.opendocument.text", zipfile.ZIP_STORED)   # first, uncompressed
        add("content.xml", content)
        add("styles.xml", _styles())
        add("meta.xml", meta)
        for n, f in enumerate(d.formulas, 1):
            add(f"Object {n}/content.xml", f)
            add(f"ObjectReplacements/Object {n}", d.pictures[n - 1], zipfile.ZIP_STORED)
        add("META-INF/manifest.xml", manifest)
