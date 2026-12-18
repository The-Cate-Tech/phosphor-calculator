# What Phosphor Calculator stands on

Phosphor Calculator's own code is GPL-3.0-or-later. This lists what it installs and
bundles, read from each package's own metadata and licence files on 2026-12-18, at the
versions named. The reasoning is in [docs/LICENSING.md](docs/LICENSING.md). It is a
careful reading, not legal advice.

## Python packages (installed by install.sh from PyPI)

| package | version read | licence (as the package declares it) | with GPL-3.0-or-later |
|---|---|---|---|
| PySide6-Essentials (Qt 6: QtCore, QtGui, QtWidgets, QtSvg) | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only (choice) | yes: used under LGPL-3.0-only |
| shiboken6 | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only (choice) | yes: used under LGPL-3.0-only |
| QtAwesome | 1.4.2 | MIT | yes |
| QtPy (QtAwesome's dependency) | 2.4.3 | MIT | yes |
| packaging (QtPy's dependency) | 26.4 | Apache-2.0 OR BSD-2-Clause (choice) | yes: used under BSD-2-Clause |
| pytest (development only) | 9.2.0 | MIT | not shipped |

## Bundled in this repository

| item | version | licence | where | licence text |
|---|---|---|---|---|
| Inter typeface (Regular, SemiBold) | 4.1 (4.001) | SIL Open Font License 1.1 | `src/phosphor_calculator/assets/fonts/` | `licenses/Inter-OFL-1.1.txt` and beside the fonts |
| Phosphor Icons font (inside QtAwesome) | 1.3.0 | MIT | installed with QtAwesome, not copied here | `licenses/Phosphor-Icons-MIT.txt` |
| Phosphor Calculator icon and lettering | 0.1.0 | trademark (TRADEMARKS.md) | `data/`, `src/phosphor_calculator/assets/` | n/a |

QtAwesome's wheel carries no separate licence file for the Phosphor Icons font; the MIT
text here was read from the upstream project (github.com/phosphor-icons/core) on the date
above.

## Not used

- No SymPy, mpmath, NumPy or any maths library yet. Basic mode has its own parser on
  `fractions.Fraction`. Scientific mode and worked steps (steps 3 and 4) will add
  dependencies; each licence is read here before the dependency is added.
- No QtNetwork, QtWebEngine, QtPdf or any other PySide6-Addons module.
- No model, no llama.cpp. Nothing is shipped (step 5 is a user-loaded plug-in).

## Not done yet, and said plainly

- **Qt's own third-party attributions** (the notices inside Qt for libraries such as
  HarfBuzz, FreeType, zlib and libpng) are not yet collected. The Burn AppImage build
  does this with a script that fails if one is missing; the same is needed here before
  the first AppImage or Flatpak (step 6).
- **Native libraries inside the wheels** have not been listed for this app.
