# Decisions, and why

Every decision is numbered and never renumbered. If you change one, say why here.

## D1. Stack: Python 3.10+, PySide6-Essentials (Qt 6), QtAwesome

Same as Phosphor, Photo, Burn and Doc Doc, so the suite shares code, look and packaging
knowledge. Essentials only: it carries QtCore, QtGui, QtWidgets and QtSvg, which is all
basic mode needs, and the wheel is a fraction of the full PySide6.

## D2. Two packages in one repo: `phosphor_math` and `phosphor_calculator`

`phosphor_math` is the engine: stdlib only, no Qt, no files, no model. Doc Doc and the
future spreadsheet can import it instead of carrying a second copy of the arithmetic.
`phosphor_calculator` is the interface. Splitting later would mean two histories; starting
split costs one extra folder.

## D3. Own parser. `eval()`, `exec()`, `compile()` and `ast.literal_eval()` are never used

Text typed, pasted or (from step 5) read out of a file by a model is untrusted input. A
hand-written recursive-descent parser can only produce numbers. `tests/test_basic.py`
scans the engine's source and fails if any of those calls appears.

## D4. Exact arithmetic on `fractions.Fraction`

The brief's rule. 0.1 + 0.2 is 3/10, and 1 ÷ 3 × 3 is 1. Binary floats are never used in
the engine: a float would give 0.30000000000000004 and 0.9999999999999999, which is the
exact failure this program exists to avoid.

## D5. Rounding happens once, in `formatting.py`, for the display only

The exact value stays in memory, in the history file and in whatever is calculated next.
A result that ends (3/10, 1/8) is shown in full, up to 60 digits. A result that never ends
(1/3) is shown to 16 significant digits, rounded half-even, and "= 1/3 exactly" appears
under it when the fraction is small enough to be worth showing.

## D6. Percent works the way a phone or pocket calculator does

Chosen by Dennis (2026-12-18) over strict maths.

- after `+` or `−`, `10%` means 10 percent of what is on the left: `100 + 10%` = 110,
  `100 − 10%` = 90
- after `×` or `÷`, and on its own, `10%` means 10 / 100: `200 × 10%` = 20, `50%` = 0.5
- a percent that is multiplied first is plain 10 / 100: `100 + 10% × 2` = 100.2
- a percent at the start of a sum is plain: `10% + 100` = 100.1
- a bracket around a lone percent keeps its meaning: `100 + (10%)` = 110
- `10%%` = 0.001

How: the parser carries "this value is a percent" as a flag and lets the operator next to
it decide what the percent means, instead of dividing by 100 the moment it sees `%`.

Why: people who reach for a simple calculator expect `100 + 10%` to give 110. The cost is
that the last case surprises people who expect the phone answer of 120; it is written
down here and in the percent key's tooltip rather than hidden.

## D7. Chaining stays exact: the display text maps back to the exact value

A display can only show 1/3 as 0.3333333333333333. If that text were re-read on the next
key press, 1 ÷ 3 × 3 would give 0.9999999999999999. So the window keeps a map from each
shown, rounded result (last answer and tape rows) to the exact `Fraction` behind it, and
the parser substitutes the exact value when it meets that exact number text. A user who
types the 16 digits by hand also gets the exact value; harmless, and arguably right.

## D8. The letter x is multiplication, from the keyboard only

The brief literally lists "+ - x /". Typing `x` or `X` inserts `×`; the parser accepts
`x`/`X` so pasted text like `2 x 3` works. **This must be revisited in step 3**: `exp`
contains an x, and scientific mode may want a variable. Until then basic mode has no
letters at all, so there is no clash.

## D9. History is kept on disk by default, capped at 200, and can be switched off

A history tape that vanishes on exit is not much of a tape. It is written to
`~/.local/share/phosphor-calculator/history.json` (XDG_DATA_HOME), mode 0600, atomically.
The menu has "Keep history between sessions" (unticking removes the file immediately) and
"Clear history". Memory is saved in the same file. Change this default if you would rather
the calculator start blank; it is one line in `store.py`.

## D10. The scientific arrow does not exist until step 3

No disabled or dead control is shown (the brief: no greyed-out clutter). The setting that
remembers the arrow's state is already in `store.py` (D13) so step 3 does not change the
settings format.

## D11. Commas are thousands separators only when well-formed

`1,000` and `1,234,567.5` are accepted. `1,5`, `1,00` and `12,34,567` are refused with
"Commas only work as thousands separators (1,000). Use a point for decimals." A comma is
never read as a decimal point: silently turning `1,5` into 15 or 1.5 is the misread the
brief warns about. Pasted text with spaces and newlines is cleaned first.

## D12. Icon: two drawings

`data/phosphor-calculator.svg` (256, with "P-Calc" lettering in phosphor green #33ff8a,
glow from wider fainter strokes, amber power dot) and
`data/phosphor-calculator-small.svg` (48 px and below: the calculator, the four signs, a
green "P" and the amber dot). Plain SVG: no filters, no patterns, no text elements, no
fonts; a test enforces it. PNG renders (16 to 256) are committed in `data/icons/` and
copied to `src/phosphor_calculator/assets/icons/`; `SOURCES.sha256` proves they match the
drawings. The four signs are white on dark keys, not the blue accent, for clarity at
small sizes; the accent is used on the operator keys in the app itself.

## D13. Limits that keep a pasted monster from freezing the window

2000 characters per expression, 5000 digits per number, 100 nested brackets
(`phosphor_math.basic`). Far beyond everyday use.

## D14. Fonts: Inter Regular and SemiBold, bundled

SIL OFL 1.1, copied from the Phosphor repo's `fontfiles` (version 4.1). Loaded with
`QFontDatabase.addApplicationFont`; the stylesheet falls back to Noto Sans, Cantarell and
DejaVu Sans if loading fails.

## D15. Icons in the app: Phosphor Icons through QtAwesome

`ph.` names (ph.list, ph.backspace, ph.copy, ph.clipboard-text, ph.trash, ph.info). MIT,
font 1.3.0 inside QtAwesome 1.4.2. QtAwesome's wheel has no licence file for that font, so
the upstream MIT text is kept in `licenses/Phosphor-Icons-MIT.txt`.

## D16. Layout

Window 360×680 default, minimum 320×560. Order top to bottom: menu bar (menu button,
memory indicator), tape (stretches), display (previous expression, entry, live preview or
error), memory row, five key rows, equals key. Each history line is one row: expression
dim on the left of the result, result bright, both right-aligned and both clickable. Keys
have fixed heights; spare height goes to the tape.

## D17. The entry font shrinks to fit

A 16-digit result does not fit at 34 px in a 320 px window. The entry picks the largest
of seven sizes (34 down to 16 px) at which the text fits and sets it through a per-widget
stylesheet, because the application stylesheet outranks `setFont`. A fresh result shows
from its first digit.

## D18. QtPdf is not in PySide6-Essentials

Found while setting up: `from PySide6 import QtPdf` fails with Essentials 6.12.1; QtPdf
ships in PySide6-Addons. Step 5 needs to rasterise PDF pages for a vision model. Options
when we get there: add PySide6-Addons (large), or a small PDF library (pypdfium2,
BSD-3/Apache-2.0, bundles PDFium). Decide at step 5, licence read first.

## D19. Flatpak app ID

`io.github.the_cate_tech.PhosphorCalculator`, chosen by Dennis (2026-12-18), tied to the
current GitHub org name. `setDesktopFileName` uses `FLATPAK_ID` when set, otherwise
`phosphor-calculator` (install.sh and AppImage). The metainfo file is at
`packaging/io.github.the_cate_tech.PhosphorCalculator.metainfo.xml`.

## D20. Plug-in transport: loopback llama-server (not built)

Chosen by Dennis (2026-12-18). The model plug-in will run llama.cpp's `llama-server` on
127.0.0.1 (or a Unix socket if the build supports it), the same way Phosphor runs models,
so the model stays loaded between problems. This is the second loopback exception after
a running Phosphor; both will live in one module, off until the user turns it on, and
stated in docs/PRIVACY.md.

## D21. v1 solve-from-file reads equations and expressions, not word problems

Chosen by Dennis (2026-12-18). In a word problem the model sets up the equation; a wrong
set-up gives a correct answer to the wrong problem, and the confirm step only helps if
the user can judge the set-up. Word problems are on the roadmap.

## D22. Distro testing through CI containers

This workspace is Ubuntu. `.github/workflows/tests.yml` runs the headless tests inside
Rocky Linux 10, Fedora, Debian and Arch containers on every push. That proves the
arithmetic, the parser and offscreen window construction on each distro's Python and
libraries. It does not prove a real desktop session; docs/TESTING.md says so.
