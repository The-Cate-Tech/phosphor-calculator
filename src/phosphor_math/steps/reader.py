# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Reading a typed problem into a tree that remembers how it was written.

Here x is a letter, the unknown; the calculator's own line reads x as "times" (D8). Any
single letter except e can be an unknown. Function names come from a fixed list; nothing is
ever passed to eval().
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from .. import markup as mk
from ..basic import CalcError

MAX_LENGTH = 400
MAX_DEPTH = 40
MAX_POWER = 200
FUNCTIONS = {"sin": "sin", "cos": "cos", "tan": "tan", "asin": "asin", "acos": "acos", "atan": "atan",
             "arcsin": "asin", "arccos": "acos", "arctan": "atan", "ln": "ln", "log": "log", "exp": "exp",
             "sqrt": "sqrt", "abs": "abs", "sinh": "sinh", "cosh": "cosh", "tanh": "tanh"}
_NAMES = sorted(FUNCTIONS, key=len, reverse=True)
_MINUS, _TIMES, _DIVIDE = "\u2212", "\u00d7", "\u00f7"


@dataclass(frozen=True)
class Num:
    value: Fraction
    text: str = ""                # as typed; "" for a worked-out number
    close: bool = False           # a 50-digit value, not an exact one


@dataclass(frozen=True)
class Raw:
    """A fraction not in lowest terms, on purpose: 3/6 on the way to 3/6 + 2/6."""
    top: int
    bottom: int


@dataclass(frozen=True)
class Var:
    name: str


@dataclass(frozen=True)
class Const:
    name: str                     # "pi" or "e"


@dataclass(frozen=True)
class Bin:
    op: str                       # + - * / ^
    a: object
    b: object
    implied: bool = False         # 2x: no sign was written


@dataclass(frozen=True)
class Neg:
    a: object


@dataclass(frozen=True)
class Pct:
    a: object


@dataclass(frozen=True)
class Fn:
    name: str
    a: object


@dataclass(frozen=True)
class Group:
    a: object


def tokens(text: str) -> list[tuple[str, str, int]]:
    out, i, n = [], 0, len(text)
    table = {"*": "*", "\u00d7": "*", "\u00b7": "*", "\u22c5": "*", "/": "/", "\u00f7": "/", "+": "+",
             "-": "-", "\u2212": "-", "\u2013": "-", "^": "^", "(": "(", ")": ")", "[": "(", "]": ")", "{": "(",
             "}": ")", "%": "%", "\u221a": "\u221a", "|": "|"}
    supers = {"\u2070": "0", "\u00b9": "1", "\u00b2": "2", "\u00b3": "3", "\u2074": "4", "\u2075": "5",
              "\u2076": "6", "\u2077": "7", "\u2078": "8", "\u2079": "9"}
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
        elif c in "0123456789" or c == "." and i + 1 < n and text[i + 1] in "0123456789":
            j, dot = i, False
            while j < n and (text[j] in "0123456789" or text[j] == "." or
                             text[j] == "," and text[j + 1:j + 4].isdigit() and len(text[j + 1:j + 4]) == 3):
                if text[j] == ".":
                    if dot:
                        raise CalcError("A number can only have one decimal point.", j)
                    dot = True
                j += 1
            num = text[i:j].replace(",", "")
            if len(num) > 60:
                raise CalcError("That number is too long for worked steps.", i)
            out.append(("num", num, i))
            i = j
        elif c in supers:
            j = i
            while j < n and text[j] in supers:
                j += 1
            out += [("^", "^", i), ("num", "".join(supers[k] for k in text[i:j]), i)]
            i = j
        elif text[i:i + 2] == "**":
            out.append(("^", "^", i))
            i += 2
        elif c in table:
            out.append((table[c], c, i))
            i += 1
        elif c in "\u03c0\u212f":
            out.append(("const", "pi" if c == "\u03c0" else "e", i))
            i += 1
        elif c.isalpha() and c.isascii():
            word = next((w for w in _NAMES if text[i:i + len(w)].lower() == w), None)
            if word:
                out.append(("fn", FUNCTIONS[word], i))
                i += len(word)
            elif text[i:i + 2].lower() == "pi":
                out.append(("const", "pi", i))
                i += 2
            elif c == "e":
                out.append(("const", "e", i))
                i += 1
            else:
                j = i
                while j < n and text[j].isalpha():
                    j += 1
                if j - i > 3:
                    raise CalcError(f"\u201c{text[i:j]}\u201d is a word. Type the equation itself, like 2x + 3 = 11.", i)
                out.append(("var", c, i))
                i += 1
        else:
            raise CalcError(f"\u201c{c}\u201d does not belong here.", i)
    return out


class Reader:
    def __init__(self, text: str):
        if len(text) > MAX_LENGTH:
            raise CalcError(f"Too long for worked steps (more than {MAX_LENGTH} characters).")
        self.t = tokens(text)
        self.i = 0
        self.depth = 0
        self.end = len(text)
        self.bars = 0

    def peek(self) -> str:
        return self.t[self.i][0] if self.i < len(self.t) else ""

    def pos(self) -> int:
        return self.t[self.i][2] if self.i < len(self.t) else self.end

    def take(self):
        self.i += 1
        return self.t[self.i - 1]

    def read(self):
        if not self.t:
            raise CalcError("One side is empty.", 0)
        tree = self.sum()
        if self.peek():
            raise CalcError("There is a ) with no ( before it." if self.peek() == ")" else
                            f"\u201c{self.t[self.i][1]}\u201d does not belong here.", self.pos())
        return tree

    def deeper(self):
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise CalcError("Too many brackets inside brackets.", self.pos())

    def sum(self):
        a = self.product()
        while self.peek() in ("+", "-"):
            op = self.take()[0]
            a = Bin(op, a, self.product())
        return a

    def product(self):
        a = self.signed()
        while True:
            k = self.peek()
            if k in ("*", "/"):
                self.take()
                a = Bin(k, a, self.signed())
            elif k in ("(", "var", "const", "fn", "\u221a") or k == "|" and not self.bars:
                a = Bin("*", a, self.power(), implied=True)
            elif k == "num":
                raise CalcError("A sign is missing before this number.", self.pos())
            else:
                return a

    def signed(self):
        if self.peek() in ("+", "-"):
            op = self.take()[0]
            self.deeper()
            a = self.signed()
            self.depth -= 1
            if op == "-" and isinstance(_bare(a), Pct):         # \u221223% is a percent too: 100 + \u221223% is 77
                return Pct(Neg(_bare(a).a))
            return Neg(a) if op == "-" else a
        return self.power()

    def power(self):
        a = self.atom()
        while self.peek() == "%":
            self.take()
            a = Pct(a)
        if self.peek() == "^":
            self.take()
            self.deeper()
            b = self.signed()
            self.depth -= 1
            if isinstance(b, Num) and b.value > MAX_POWER:
                raise CalcError(f"Powers go up to {MAX_POWER} in worked steps.", self.pos())
            return Bin("^", a, b)
        return a

    def atom(self):
        k, at = self.peek(), self.pos()
        if not k:
            raise CalcError("It stops too early: something is missing at the end.", at)
        if k == "num":
            text = self.take()[1]
            return Num(Fraction(text if text[0] != "." else "0" + text), text)
        if k == "var":
            return Var(self.take()[1])
        if k == "const":
            return Const(self.take()[1])
        if k == "(":
            self.take()
            self.deeper()
            bars, self.bars = self.bars, 0
            a = self.sum()
            self.bars = bars
            self.depth -= 1
            if self.peek() != ")":
                raise CalcError("A ( is missing its closing ).", at)
            self.take()
            return a if isinstance(a, Pct) else Group(a)        # (10%) is still a percent (D6)
        if k == "|":
            self.take()
            self.deeper()
            self.bars += 1
            a = self.sum()
            self.bars -= 1
            self.depth -= 1
            if self.peek() != "|":
                raise CalcError("A | is missing its partner.", at)
            self.take()
            return Fn("abs", a)
        if k == "\u221a":
            self.take()
            self.deeper()
            a = self.atom()
            self.depth -= 1
            return Fn("sqrt", a.a if isinstance(a, Group) else a)
        if k == "fn":
            _, name, _ = self.take()
            if self.peek() == "^":                       # sin^2(x) and sin²(x) mean (sin x)^2
                self.take()
                if self.peek() != "num":
                    raise CalcError("Write the inverse as asin(x), not sin^-1(x).", self.pos())
                p = self.atom()
                return Bin("^", Fn(name, self.argument(at)), p)
            return Fn(name, self.argument(at))
        raise CalcError(f"Something is missing before \u201c{self.t[self.i][1]}\u201d.", at)

    def argument(self, at):
        self.deeper()
        if self.peek() != "(":
            raise CalcError("Put brackets after a function, like sin(x).", at)
        a = self.atom()
        self.depth -= 1
        return a.a if isinstance(a, Group) else a


def read(text: str):
    return Reader(text).read()


# ------------------------------------------------------------------ writing a tree
def _prec(t) -> int:
    if isinstance(t, Bin):
        return {"+": 1, "-": 1, "*": 2, "/": 2, "^": 4}[t.op]
    if isinstance(t, Neg):
        return 1
    if isinstance(t, Num) and t.value < 0:
        return 1
    return 5


def number(value: Fraction, close: bool = False, fractions: bool = True):
    """A worked-out number the way a person would write it: 0.5, 1/3, or \u2248 for a close one."""
    from ..formatting import MINUS, format_number, is_exact_decimal

    if close:
        return format_number(Fraction(value).limit_denominator(10 ** 30))
    if value.denominator != 1 and (fractions or not is_exact_decimal(value) or len(format_number(value)) > 12):
        f = mk.frac(str(abs(value.numerator)), str(value.denominator))
        return mk.row(MINUS, f) if value < 0 else f
    return format_number(value)


def _bare(t):
    return _bare(t.a) if isinstance(t, Group) else t


def write(t, fractions: bool = True, first: bool = True):
    """The tree as markup. Brackets appear where they were typed or where the maths needs them.
    first: nothing stands to the left, so a minus there needs no brackets (\u22122x, but 3 \u00d7 (\u22122)x)."""
    def w(x, first=True):
        return write(x, fractions, first)

    def wrap(x, p, right=False, first=False):
        m = w(x, first)
        if first and isinstance(x, Neg) and p == 2:
            return m
        q = _prec(x)
        return mk.paren(m) if q < p or right and q == p and p < 4 else m

    if isinstance(t, Num):
        return t.text or number(t.value, t.close, fractions)
    if isinstance(t, Raw):
        f = mk.frac(str(abs(t.top)), str(t.bottom))
        return mk.row(_MINUS, f) if t.top < 0 else f
    if isinstance(t, Var):
        return t.name
    if isinstance(t, Const):
        return {"pi": "\u03c0", "e": "\u212f"}[t.name]
    if isinstance(t, Group):
        inner = w(t.a)
        if isinstance(t.a, (Num, Raw)) and (not isinstance(t.a, Num) or t.a.value >= 0):
            return inner
        return mk.paren(inner)
    if isinstance(t, Neg):
        return mk.row(_MINUS, wrap(t.a, 2))
    if isinstance(t, Pct):
        return mk.row(wrap(t.a, 5), "%")
    if isinstance(t, Fn):
        if t.name == "sqrt":
            return mk.sqrt(w(t.a))
        if t.name == "abs":
            return mk.row("|", w(t.a), "|")
        return mk.row({"asin": "arcsin", "acos": "arccos", "atan": "arctan"}.get(t.name, t.name), mk.paren(w(t.a)))
    a, b = t.a, t.b
    if t.op == "^":
        base = w(a)
        if not isinstance(a, (Var, Const, Group, Fn)) and not (isinstance(a, Num) and a.value >= 0 and a.value.denominator == 1):
            base = mk.paren(base)
        if isinstance(a, Fn) and a.name != "sqrt" or isinstance(a, Fn):
            base = mk.paren(w(a))
        return mk.sup(base, w(b.a if isinstance(b, Group) else b))
    if t.op == "/":
        if fractions:
            return mk.frac(w(a.a if isinstance(a, Group) else a), w(b.a if isinstance(b, Group) else b))
        return mk.row(wrap(a, 2, first=first), f" {_DIVIDE} ", wrap(b, 2, True))
    if t.op == "*":
        left, right = wrap(a, 2, first=first), wrap(b, 2, True)
        return mk.row(left, "" if t.implied and not isinstance(b, (Num, Raw)) else f" {_TIMES} ", right)
    sign = " + " if t.op == "+" else f" {_MINUS} "
    return mk.row(w(a, first), sign, wrap(b, 2) if _prec(b) == 1 else w(b, False))


def letters(t) -> set[str]:
    if isinstance(t, Var):
        return {t.name}
    out: set[str] = set()
    for k in ("a", "b"):
        x = getattr(t, k, None)
        if x is not None:
            out |= letters(x)
    return out


def has_decimal(t) -> bool:
    if isinstance(t, Num):
        return "." in t.text
    return any(has_decimal(getattr(t, k)) for k in ("a", "b") if getattr(t, k, None) is not None)
