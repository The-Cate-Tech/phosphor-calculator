# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Written maths as plain data, and that data as text, LaTeX, MathML and StarMath.

The step generator writes maths once, as nested lists (so it travels as JSON), and every
output is made from the same lists: the screen and the PDF (drawn by the app), the .odt
(MathML plus StarMath, so LibreOffice and Phosphor Doc-Docs open real, editable formulas),
copied text, and LaTeX. None of them can say something the others don't.

    "2x"                       letters, numbers and signs
    ["row", a, b, ...]         side by side
    ["frac", top, bottom]
    ["sup", base, power]
    ["sqrt", inside]
    ["paren", inside]          brackets that grow with what is in them
"""

from __future__ import annotations

from html import escape

__all__ = ["row", "frac", "sup", "sqrt", "paren", "to_text", "to_latex", "to_mathml", "to_starmath", "valid"]

_KINDS = {"row": None, "frac": 2, "sup": 2, "sqrt": 1, "paren": 1}


def row(*items):
    flat = []
    for it in items:
        if isinstance(it, list) and it[0] == "row":
            flat += it[1:]
        elif it != "":
            flat.append(it)
    return flat[0] if len(flat) == 1 else ["row", *flat]


def frac(a, b):
    return ["frac", a, b]


def sup(a, b):
    return ["sup", a, b]


def sqrt(a):
    return ["sqrt", a]


def paren(a):
    return ["paren", a]


def valid(m, depth: int = 0) -> bool:
    """True if `m` is well-formed: checked before anything from another process is drawn."""
    if isinstance(m, str):
        return len(m) <= 4000
    if not isinstance(m, list) or not m or depth > 60 or not isinstance(m[0], str) or m[0] not in _KINDS:
        return False
    want = _KINDS[m[0]]
    return (want is None or len(m) == want + 1) and all(valid(x, depth + 1) for x in m[1:])


def _simple(m) -> bool:
    return isinstance(m, str) and m.replace(".", "").replace(",", "").isalnum()


def to_text(m) -> str:
    """One line of plain text that can be typed back in: (x + 1)/2, x^2, √(5)."""
    if isinstance(m, str):
        return m.replace("\u2009", " ")
    kind, args = m[0], m[1:]
    if kind == "row":
        return "".join(to_text(a) for a in args)
    if kind == "frac":
        top, bottom = args
        if top == "d":
            return f"d/{to_text(bottom)} "
        t = to_text(top) if _simple(top) or isinstance(top, list) and top[0] == "paren" else f"({to_text(top)})"
        # 1/2a would read as (1/2)a, so only a lone number or letter goes under the line bare
        alone = isinstance(bottom, str) and (bottom.replace(".", "").isdigit() or len(bottom) == 1)
        return f"{t}/{to_text(bottom)}" if alone or isinstance(bottom, list) and bottom[0] == "paren" else f"{t}/({to_text(bottom)})"
    if kind == "sup":
        base, exp = args
        b = to_text(base) if _simple(base) or isinstance(base, list) and base[0] == "paren" else f"({to_text(base)})"
        return f"{b}^{to_text(exp)}" if _simple(exp) else f"{b}^({to_text(exp)})"
    if kind == "sqrt" and isinstance(args[0], str) and args[0].isalnum() and (args[0].isdigit() or len(args[0]) == 1):
        return f"\u221a{args[0]}"
    return ("\u221a" if kind == "sqrt" else "") + f"({to_text(args[0])})"


_TEX = {"\u00d7": r" \times ", "\u00f7": r" \div ", "\u2212": "-", "\u00b7": r" \cdot ", "\u03c0": r"\pi ",
        "\u222b": r"\int ", "\u2248": r" \approx ", "\u2260": r" \ne ", "\u00b1": r" \pm ", "%": r"\%",
        "\u212f": "e", "\u2009": r"\,", "\u2032": "'", "\u00b0": r"^\circ "}
_FUNCS = ("arcsin", "arccos", "arctan", "sinh", "cosh", "tanh", "sin", "cos", "tan", "sec", "csc", "cot", "ln", "log")


def to_latex(m) -> str:
    if isinstance(m, str):
        s = "".join(_TEX.get(c, c) for c in m)
        for f in _FUNCS:
            if m == f:
                return rf"\{f} "
        return s if len(m) < 2 or not m.replace(" ", "").isalpha() or len(m.replace(" ", "")) < 3 else rf"\text{{{s}}}"
    kind, args = m[0], [to_latex(a) for a in m[1:]]
    if kind == "row":
        return "".join(args)
    if kind == "frac":
        return rf"\frac{{{args[0]}}}{{{args[1]}}}"
    if kind == "sup":
        return f"{{{args[0]}}}^{{{args[1]}}}"
    return rf"\sqrt{{{args[0]}}}" if kind == "sqrt" else rf"\left({args[0]}\right)"


def _atoms(text: str) -> list[tuple[str, str]]:
    """Split "2x + 1" into numbers, names and signs."""
    out, i = [], 0
    while i < len(text):
        c = text[i]
        if c in " \u2009":
            i += 1
            continue
        j = i + 1
        if c.isdigit() or c == ".":
            while j < len(text) and (text[j].isdigit() or text[j] in ".,"):
                j += 1
            out.append(("n", text[i:j]))
        elif c.isalpha():
            fn = next((f for f in _FUNCS if text.startswith(f, i)), None)
            j = i + len(fn) if fn else j
            word = text[i:].split(" ")[0]
            if not fn and (len(word) > 2 or word in ("or", "to")) and word.isalpha():
                out.append(("w", word))
                i += len(word)
                continue
            out.append(("i", text[i:j]))
        else:
            out.append(("o", c))
        i = j
    return out


def to_mathml(m) -> str:
    """The inside of a <math> element (presentation MathML)."""
    if isinstance(m, str):
        return "".join({"n": "<mn>{}</mn>", "i": "<mi>{}</mi>", "o": "<mo>{}</mo>",
                         "w": "<mtext>\u00a0{}\u00a0</mtext>"}[k].format(escape(t))
                       for k, t in _atoms(m))
    kind, args = m[0], [f"<mrow>{to_mathml(a)}</mrow>" for a in m[1:]]
    if kind == "row":
        return "".join(to_mathml(a) for a in m[1:])
    if kind == "paren":
        return f'<mrow><mo fence="true" stretchy="true">(</mo>{args[0]}<mo fence="true" stretchy="true">)</mo></mrow>'
    return {"frac": "<mfrac>{}</mfrac>", "sup": "<msup>{}</msup>", "sqrt": "<msqrt>{}</msqrt>"}[kind].format("".join(args))


_STAR = {"\u00d7": "times", "\u00f7": "div", "\u2212": "-", "\u00b7": "cdot", "\u03c0": "%pi", "\u222b": "int",
         "\u2248": "approx", "\u2260": "<>", "\u00b1": "+-", "%": "\"%\"", "(": "\"(\"", ")": "\")\"",
         "|": "\"|\"", "=": "=", "+": "+", "/": "\"/\""}


def to_starmath(m) -> str:
    """LibreOffice Math's own language: what you see when you double-click the formula."""
    if isinstance(m, str):
        parts, prev = [], "o"
        for k, t in _atoms(m):
            if k == "o":
                s = _STAR.get(t, f'"{t}"')
                # a sign needs something on both sides, so give it an empty partner where there is none
                if s in ("times", "div", "cdot", "=", "approx", "<>") and prev == "o":
                    s = "{} " + s
                parts.append(s)
            elif k == "w":
                parts.append(f'" {t} "')
            else:
                parts.append(f'"{t}"' if len(t) > 1 and k == "i" and t not in ("sin", "cos", "tan", "ln", "log",
                                                                              "sinh", "cosh", "tanh") else t)
            prev = k
        return " ".join(parts)
    kind, args = m[0], [to_starmath(a) for a in m[1:]]
    if kind == "row":
        text = " ".join(args)
        words = text.split(" ")
        if words and words[-1] in ("times", "div", "cdot", "=", "approx", "<>", "+", "-"):
            text += " {}"
        return text
    if kind == "frac":
        return f"{{{{{args[0]}}} over {{{args[1]}}}}}"
    if kind == "sup":
        return f"{{{args[0]}}}^{{{args[1]}}}"
    return f"sqrt{{{args[0]}}}" if kind == "sqrt" else f"left ( {args[0]} right )"
