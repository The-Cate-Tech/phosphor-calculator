# Decisions, and why

Every decision is numbered and never renumbered. If you change one, say why here.

## D1. Stack: Python 3.10+, PySide6-Essentials (Qt 6), QtAwesome

Same as Phosphor, Photo, Burn and Doc Doc, so the suite shares code, look and packaging
knowledge. Essentials only: it carries QtCore, QtGui, QtWidgets and QtSvg, which is all
basic mode needs, and the wheel is a fraction of the full PySide6.

## D2. Two packages in one repo: `phosphor_math` and `phosphor_calculator`

`phosphor_math` is the engine: no Qt, no files, no model. Everyday arithmetic (`basic.py`) uses the
standard library only; `scientific.py` adds mpmath, and `steps/` adds SymPy, each loaded only when
it is needed. Doc-Docs and the future spreadsheet can import it instead of carrying a second copy
of the arithmetic. `phosphor_calculator` is the interface. Splitting later would mean two
histories; starting split costs one extra folder. A test holds the engine to these imports.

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

## D8. The letter x is multiplication on the display, and a letter in a problem

On the main display, typing `x` or `X` inserts `×`, and `2 x 3` works when pasted. Function names
that hold an x (`exp`) are read as names. In "Solve with steps", x is an unknown, as everyone
writes it, and `*` or `×` multiplies. Two places, two meanings, because that is what people type in
each; the display has no unknowns at all, so nothing there is ambiguous. (Revisited in 0.2.0, as
0.1.0 said it must be.)

## D9. History is kept on disk by default, capped at 200, and can be switched off

A history tape that vanishes on exit is not much of a tape. It is written to
`~/.local/share/phosphor-calculator/history.json` (XDG_DATA_HOME), mode 0600, atomically.
The menu has "Keep history between sessions" (unticking removes the file immediately) and
"Clear history". Memory is saved in the same file. Change this default if you would rather
the calculator start blank; it is one line in `store.py`.

## D10. One arrow on the edge opens the scientific keys

0.1.0 had no arrow, because a control that does nothing is clutter. 0.2.0 has it: one narrow
arrow on the right edge of the keypad. It opens a panel beside the keys; the everyday keys do not
move or change. The window grows by the panel's width and shrinks back. The state is remembered.

## D11. Commas are thousands separators only when well-formed

`1,000` and `1,234,567.5` are accepted. `1,5`, `1,00` and `12,34,567` are refused with
"Commas only separate thousands (1,000). Use a point for decimals." A comma is
never read as a decimal point: silently turning `1,5` into 15 or 1.5 is the misread the
brief warns about. Pasted text with spaces and newlines is cleaned first.

## D12. Icon: the suite's dark tile, "P-Calc", two drawings

Dennis chose the lettering "P-Calc" (2026-12-18) and later one style for the whole suite: a dark
rounded tile, the app's object in white lines, the word in phosphor green. 0.2.0 redraws the icon
that way. `scripts/make-icon.py` draws the lettering from Inter ExtraBold outlines, so the SVG
needs no font. `phosphor-calculator-small.svg` drops the word at 24 px and below, where it could
not be read. Plain SVG: no filters, patterns, text elements or fonts; a test enforces it. PNGs from
16 to 512 are committed, and `SOURCES.sha256` proves they match the drawings.

## D13. Limits that keep a pasted monster from freezing the window

2000 characters per sum, 4000 digits per number, 100 nested brackets, and powers of ten to 10,000
(`phosphor_math.basic`). Far beyond everyday use. See D23 for why digits are 4000 and not 5000.

## D14. Fonts: Inter Regular and SemiBold, bundled

SIL OFL 1.1, copied from the Phosphor repo's `fontfiles` (version 4.1). Loaded with
`QFontDatabase.addApplicationFont`; the stylesheet falls back to Noto Sans, Cantarell and
DejaVu Sans if loading fails.

## D15. Icons in the app: Phosphor Icons through QtAwesome

`ph.` names (ph.list, ph.backspace, ph.copy, ph.clipboard-text, ph.trash, ph.info). MIT,
font 1.3.0 inside QtAwesome 1.4.2. QtAwesome's wheel has no licence file for that font, so
the upstream MIT text is kept in `licenses/Phosphor-Icons-MIT.txt`.

## D16. Layout

Window 376×700 to start, 336×570 at the smallest; the scientific panel adds its own width. Top to
bottom: menu bar (menu, memory and angle indicators), tape (stretches), display (previous sum,
entry, live answer or the reason there is none), memory row, five key rows, equals, and the credit
line (D32). Each history line is one row: the sum dim on the left of the result, the result bright,
both right-aligned and both clickable. Keys have fixed heights; spare height goes to the tape.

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

## D19. App ID `io.github.the_cate_tech.PhosphorCalculator`

Chosen by Dennis (2026-12-18), tied to the GitHub name. From 0.2.0 it names the menu entry, the
store listing and the icon in every package, not only the Flatpak, so GNOME matches the window, the
menu entry and the listing to each other wherever it was installed from. The command stays
`phosphor-calculator`.

## D20. The model for reading pictures: a loopback llama-server (not built)

Chosen by Dennis (2026-12-18). It will run llama.cpp's `llama-server` on 127.0.0.1, the way
Phosphor runs models, so the model stays loaded between problems. It will live in one module, off
until the user turns it on, and docs/PRIVACY.md will say so. Not in 0.2.0: the brief puts it after
the panel and the worked steps have been tried and found solid.

## D21. v1 solve-from-file reads equations and expressions, not word problems

Chosen by Dennis (2026-12-18). In a word problem the model sets up the equation; a wrong
set-up gives a correct answer to the wrong problem, and the confirm step only helps if
the user can judge the set-up. Word problems are on the roadmap.

## D22. Distro testing through CI containers

This workspace is Ubuntu. `.github/workflows/tests.yml` runs the headless tests inside
Rocky Linux 10, Fedora, Debian and Arch containers on every push. That proves the
arithmetic, the parser and offscreen window construction on each distro's Python and
libraries. It does not prove a real desktop session; docs/TESTING.md says so.

## D23. A number may have 4000 digits, because Python refuses to print more than 4300

Found on 2026-12-23. Typing `1e4500` and pressing Enter crashed the sum and then every sum after
it: Python stops turning very long whole numbers into text, for safety, and the history could no
longer be saved. The limit is now below Python's own, sizes are judged from the number's bits
without printing it, and anything larger gets a sentence saying it is too large.

## D24. Two kinds of answer: exact, and close to 50 digits

Whole numbers, fractions and what they lead to stay exact, including where scientific functions
have exact answers: √16, sin(30), log(1000), 8^(2/3). Everything else is worked to 50 digits with
mpmath and carried on at that length, and the display says "≈" so the two are never confused.
Rounding dust is removed where the answer is known to be zero (√2 × √2 − 2 = 0). "Never use
floats" can't mean "always exact" for sines and logs; it can mean the calculator says which it is.

## D25. The number e has its own sign, ℯ

`2e+3` is how computers write 2000, and also how a person writes "2 times e, plus 3". One text
can't mean both. The e key and a typed `e` that isn't after a digit give ℯ (U+212F), so 2ℯ + 3 is
8.43… and 2e+3 is 2000. Inter has no ℯ and no ∛, so `assets/fonts/PhosphorSigns-Regular.ttf`
carries those two signs, made from Inter's own shapes by `scripts/make-signs-font.py` and under the
same Open Font License (which is why it has a different name).

## D26. Every step is checked before it is shown

The steps are written by rules in `phosphor_math/steps`, never by a model. After writing them, the
engine checks each line against the line before (same value, or same solutions), solves the
problem again on its own, and puts each answer back into the original. If any line fails, the steps
are thrown away and only the checked answer is shown, saying so. If the answer itself can't be
confirmed, nothing is shown but the reason. A worked sum must also match what the main display gives
for the same text, so the two can never disagree. `tests/test_steps.py` sabotages the step writer on
purpose to prove that a false step and a false answer never reach the screen.

## D27. Worked steps run in a process of their own, with limits

Some short problems have no neat answer and can keep a solver busy for hours. A thread can't be
stopped; a process can. `python -m phosphor_math.worker` gets the problem on its standard input,
may use 1.5 GB of memory and 30 seconds of processor time, and is stopped after 12 seconds. The
window never waits for it, and Stop works at once. The reply is checked before it is used.

## D28. The Phosphor link: a socket file, off by default

The suite's rule for every app (design guide, "Phosphor and local models"): one JSON request per
line over `$XDG_RUNTIME_DIR/phosphor-calculator.sock`, readable only by its owner, off until
switched on, with `--tool-schema` listing the tools. It is an AF_UNIX socket: a file, with no
address and no port. P-Calc offers two tools, `calculate` and `worked_solution`, so a local model
can hand the arithmetic to an engine instead of guessing. The link can't see the history, the
memory or the display. `link.py` is the one file allowed to import `socket`, and a test holds it to
AF_UNIX. In the Flatpak the file is in `$XDG_RUNTIME_DIR/app/<app ID>/`, the only folder a sandbox
shares.

## D29. Documents carry real formulas, and a picture of each

"Save as document" writes OpenDocument Text with one formula object per line, so Doc-Docs,
LibreOffice and others can edit them. A program without a formula editor would show an empty
frame, so every formula also carries a picture at 300 dpi, which is what the format has pictures
for. Checked in LibreOffice with and without its Math part. Written by hand with the standard
library: the format is a zip of XML, and it saves a dependency.

## D30. Open brackets are closed for you

`sin(30` and Enter gives 0.5, the way every pocket calculator behaves. The sum on the tape shows
the brackets it was worked out with, so nothing is hidden. Extra closing brackets are an error.

## D31. Packages: two self-contained, three that use what the system has

- **RPM and AppImage** carry their own Python, Qt and SymPy in one folder, built by
  `scripts/build-bundle.sh` from pinned, hash-checked files. On RHEL and Rocky 10, PySide6 and
  SymPy are not in BaseOS or AppStream, and the suite's rule is that a package may require nothing
  outside those. The cost is size.
- **.deb and Arch** use the distribution's own Python and Qt, because Debian 13 and Arch have every
  part. They keep the program in `/usr/share/phosphor-calculator`, not in Python's shared folder, so
  a new Python version doesn't lose it, and start it with `python3 -I` so nothing from `pip` in a
  home folder can break it.
- **Flatpak** brings the same pinned files on the Freedesktop runtime, and asks for a window and
  nothing else: no network, no files. Saving goes through the desktop's file dialog. Its build
  downloads only listed, hashed files, the way Flathub asks. Not submitted there: Dennis is
  waiting until the suite is complete.
- GitHub never builds release files. They are built on Petra, so the files people download are the
  ones that were tested (the suite's release policy, 2026-12-21).

## D32. "Phosphor Calculator 0.2.0 · By Dennis Godowsky, a.k.a. Cate-Tech" along the bottom edge

Asked for by Dennis (2026-12-22): name, version and credit, on the top or bottom bar, small and out
of the way. It is on the bottom edge of both windows, below the keys, where nothing else is. Its
size follows the window's width so it is never cut off; a test checks three widths. The text comes
from one place in the code, so the version can't fall behind.

## D33. Two windows share one history file, and the last one closed wins

Known, and left alone in 0.2.0. Merging two histories needs rules about memory and order that
nobody has asked for. Running a second copy is unusual for a calculator, and nothing is damaged:
the file is replaced whole.

## D34. The title bar is ours on Wayland

GNOME on Wayland leaves the title bar to each app. Qt has two to choose from. The GNOME-style one
follows the desktop's light or dark setting whatever the app asks for, so on a light desktop it was
a white bar over a dark calculator (seen in GNOME 49 on Rocky 10.3). P-Calc uses the other, which
takes the app's colours. The cost: square corners, and minimize and maximize buttons even where
GNOME is set to hide them. `QT_WAYLAND_DECORATION=adwaita phosphor-calculator` brings the other one
back. KDE and X11 draw their own title bars and ignore all of this.

## D35. The RPM reaches people through the Phosphor repository

One signed repository, `phosphor-packages`, serves every Phosphor app, so P-Calc shows up in GNOME
Software beside the others and updates with the system. Dennis put this first (2026-12-23), ahead
of the other packages. Until 0.2.0 has a release page, the unsigned RPM and its `SHA256SUMS` are on
the branch `rpm-0.2.0`, where the repository's tool finds them. The tool checks the RPM against the
suite's store standards, signs a copy with a key that exists only on Dennis's computer, and serves
that copy. GitHub signs nothing. A version already in the repository is never replaced: a fix gets a
new version number.
