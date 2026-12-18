# Changelog

Every release says what changed, and anything that changes how a sum is worked out says
so in bold with the decision number from [docs/DECISIONS.md](docs/DECISIONS.md).

## 0.1.0 (2026-12-18): first working version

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
