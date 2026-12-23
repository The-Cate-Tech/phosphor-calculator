# Changelog

Every release says what changed, and anything that changes how a sum is worked out says
so in bold with the decision number from [docs/DECISIONS.md](docs/DECISIONS.md).

## 0.2.0 (2026-12-23): scientific keys, worked steps, packages

### New

- **Scientific keys behind one arrow** (Ctrl+T, D10): powers, square and cube roots, sine, cosine, tangent
  and their inverses, ln, log, factorial, distance from zero, π and ℯ, the last answer, and
  degrees or radians. `log2(` can be typed. Exact where an exact answer exists, 50 digits where it doesn't, and "≈" says
  which (D24).
- **Solve with steps** (Ctrl+Enter): sums, linear equations, quadratics by square roots, factoring,
  formula or completing the square, two equations with two unknowns, derivatives and integrals. Every line is
  checked before it is shown (D26). When there is no honest working to show, it gives the checked
  answer and says so.
- **Save the working** as a PDF, or as a document with formulas you can edit (D29). "Open in
  Doc-Docs" appears when Phosphor Doc-Docs is installed.
- **The Phosphor link** (D28), off by default: a local model can ask P-Calc to do the arithmetic.
- In a terminal: `phosphor-calculator "0.1 + 0.2"`, `--steps "2x + 3 = 11"`, `--selftest`.
- The name, version and "By Dennis Godowsky, a.k.a. Cate-Tech" along the bottom edge (D32).
- The suite's dark-tile icon, still reading "P-Calc" (D12).
- Packages: RPM, AppImage, Flatpak, .deb, Arch PKGBUILD and source tarballs (D31).

### Changed

- **Open brackets are closed for you** when you press Enter (D30). 0.1.0 called that an error.
- Ctrl+C copies the result when nothing is selected.
- The comma on a European number pad is a decimal point.

### Fixed

- A number such as `1e4500` jammed the calculator: every sum after it failed until a restart (D23).
- Clicking a result while a number was half typed joined the two: 5 and 110 became 5110. It now
  replaces the half-typed number.
- Backspacing a result with commas left them in the wrong places, and Enter then refused it.
- A very small result was no longer exact when used in the next sum.
- Letters got onto the display through right-click paste, drag and drop, and input methods.
- Typing inside a result wiped it instead of editing it.
- A long run of minus signs (about a thousand) crashed the sum.
- Long explanations of what is wrong were cut off.
- The window opened at its smallest width instead of its normal one.
- The right-click menu had the display's very large text.
- A white title bar on GNOME when the desktop is in its light style (D34).
- `install.sh` could say system libraries were missing when they weren't, went on when they were,
  and did not check that the result works. It does now.

## 0.1.0 (2026-12-18, never published): first working version

Basic mode, complete. Scientific mode, worked steps, the model plug-in and packages are
not built yet (see [docs/ROADMAP.md](docs/ROADMAP.md)).

- Keypad and keyboard entry: + − × ÷, percent, brackets, clear and backspace. Typing
  `*`, `/`, `-` or `x` gives the real signs.
- **Exact arithmetic** (D4): 0.1 + 0.2 = 0.3 and 1 ÷ 3 × 3 = 1. Binary floats are never
  used. A result that never ends is rounded once, for the display only, to 16 significant
  digits, with its exact fraction shown underneath where it is short enough to help.
- **Phone-style percent** (D6): 100 + 10% = 110, 200 × 10% = 20, 50% = 0.5.
- Implicit multiplication before a bracket: 2(3 + 4) = 14.
- Memory: MC, MR, M+, M−, kept between sessions with the history.
- History tape: every sum and its result on one line; click either to reuse it. Kept on
  this computer only, capped at 200 lines, can be switched off (which deletes the file)
  and cleared from the menu.
- Thousands commas on the display (optional). Commas are accepted in typed or pasted
  numbers only when they are well-formed separators; `1,5` is refused with the reason.
- App icon: a dark Phosphor Modern calculator showing "P-Calc" with the four signs, plus
  a small variant without lettering for 48 px and below.
- `install.sh`: per-user install into its own virtual environment. Never uses sudo.
- No network code, no telemetry, no update checks. A test fails if networking is imported.
