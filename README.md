# Phosphor Calculator

A calculator that looks simple and gets the arithmetic right. Part of the Phosphor suite
by Cate-Tech.

![Phosphor Calculator](docs/images/basic.png)

**Status: 0.1.0, first working version.** Basic mode is complete. Built and tested headless
in a development container; **not yet run on Rocky Linux 10** or any real desktop. See
[docs/TESTING.md](docs/TESTING.md) for exactly what has and hasn't been tested.

## What it does today

- **Exact everyday arithmetic.** 0.1 + 0.2 shows 0.3, and 1 ÷ 3 × 3 shows 1. Every number
  is a whole-number fraction; binary floats are never used.
- **Keypad and keyboard.** + − × ÷, percent, brackets, backspace, clear. Type `*`, `/`,
  `-` or `x` and the real signs appear.
- **History tape.** Each line is a sum and its result. Click the sum to put it back, or
  the result to use it in the next sum.
- **Memory.** MC, MR, M+, M−.
- **Percent the way a phone does it.** 100 + 10% = 110. 200 × 10% = 20.
- **Nothing leaves your computer.** No network code, no telemetry, no update checks
  ([docs/PRIVACY.md](docs/PRIVACY.md)).

## What is coming, in order

Scientific panel behind one arrow, then worked steps for typed problems, then the optional
local model for reading equations from images and documents, then AppImage, tarball and
Flatpak. Details in [docs/ROADMAP.md](docs/ROADMAP.md).

## Install from source

Needs Python 3.10 or newer. Nothing is installed system-wide.

```bash
git clone https://github.com/The-Cate-Tech/phosphor-calculator.git
cd phosphor-calculator
./install.sh
```

Remove it with `./install.sh --uninstall`.

## How the answers are worked out

The arithmetic lives in `src/phosphor_math`, a separate package with no Qt, no files and
no model in it, so Phosphor Doc Doc and the future spreadsheet can import the same code.
Why each choice was made is in [docs/DECISIONS.md](docs/DECISIONS.md).

## Licence

GPL-3.0-or-later. Copyright (C) 2026 Dennis Godowsky. The names and the icon are
trademarks: see [TRADEMARKS.md](TRADEMARKS.md). What it stands on:
[THIRD-PARTY.md](THIRD-PARTY.md).
