# Phosphor Calculator

A calculator that opens simple, gets the arithmetic right, and can show its working. Part of the
Phosphor suite by Cate-Tech. For Rocky Linux and RHEL 10, Fedora, Debian and Arch.

![Phosphor Calculator](docs/images/basic.png)

## What it does

- **Exact everyday sums.** 0.1 + 0.2 is 0.3, and 1 ÷ 3 × 3 is 1. When an answer has to be rounded,
  it says "≈".
- **Percent the way a phone does it.** 100 + 10% is 110. 200 × 10% is 20.
- **A history tape.** Click a sum to put it back, or a result to use it in the next one.
- **Scientific keys behind one arrow.** Powers, roots, sines, logs, factorials, π and ℯ, in degrees
  or radians, worked to 50 digits.
- **Solve with steps** (Ctrl+Enter). Sums, equations, quadratics four ways, two equations with two
  unknowns, derivatives and integrals. Every line is checked before you see it. If it can't show
  honest working, it says so.
- **Take the working with you** as a PDF, or as a document with formulas you can edit.
- **Nothing leaves your computer.** No network, no account, no telemetry, no update checks
  ([docs/PRIVACY.md](docs/PRIVACY.md)).

![An equation solved step by step](docs/images/steps.png)

It does not read equations from photos or scans yet. That comes next ([docs/ROADMAP.md](docs/ROADMAP.md)).

## Install

### Rocky, RHEL and Alma 10, and Fedora: GNOME Software or dnf

Add the Phosphor repository once. It is signed, and updates then arrive with your system's own:

```bash
sudo dnf install https://the-cate-tech.github.io/phosphor-packages/phosphor-repo.rpm
```

Then open **Software** and search for **Phosphor**, or run:

```bash
sudo dnf install phosphor-calculator
```

More about the repository: [phosphor-packages](https://github.com/The-Cate-Tech/phosphor-packages).

### Everything else

These files are on the [releases page](https://github.com/The-Cate-Tech/phosphor-calculator/releases)
once a version is released. Check a download with `sha256sum -c SHA256SUMS --ignore-missing`.

**Debian 13 and newer**

```bash
sudo apt install ./phosphor-calculator_0.2.0_all.deb
```

**Arch**: put `PKGBUILD` in an empty folder and, in that folder:

```bash
makepkg -si
```

**Flatpak**, on any distribution with Flathub set up:

```bash
flatpak install --user ./phosphor-calculator-0.2.0.flatpak
```

**AppImage**, on most desktops from 2021 or later (glibc 2.34):

```bash
chmod +x Phosphor-Calculator-0.2.0-x86_64.AppImage
./Phosphor-Calculator-0.2.0-x86_64.AppImage
```

**From source**, for your user only and without sudo (Python 3.10 or newer; downloads its parts from PyPI):

```bash
git clone https://github.com/The-Cate-Tech/phosphor-calculator.git
cd phosphor-calculator
./install.sh
```

`./install.sh --uninstall` removes it.

## In a terminal

```bash
phosphor-calculator "0.1 + 0.2"
phosphor-calculator --steps "2x + 3 = 11"
phosphor-calculator --selftest
```

The last one checks that your copy works, without opening a window.

## Keys

| key | does |
|---|---|
| Enter or `=` | the answer |
| Esc | clear |
| `*` `/` `-` `x` | × ÷ − × |
| `^` `!` `sqrt` `pi` `e` | powers, factorial, √, π, ℯ (type them with the arrow open) |
| Ctrl+C | copy the result, or what is selected |
| Ctrl+T | show or hide the scientific keys |
| Ctrl+Enter | solve with steps |

## How it is built, and why

- [docs/DECISIONS.md](docs/DECISIONS.md): every choice, numbered, with its reason
- [docs/TESTING.md](docs/TESTING.md): what was tested, where, and what was not
- [docs/PRIVACY.md](docs/PRIVACY.md): what is stored, and how "no network" is proved
- [docs/CONNECTIONS.md](docs/CONNECTIONS.md): how it works with the other Phosphor apps
- [docs/PACKAGING.md](docs/PACKAGING.md): building every package yourself
- [docs/ROADMAP.md](docs/ROADMAP.md): what comes next
- [CHANGELOG.md](CHANGELOG.md): what changed

The arithmetic is in `src/phosphor_math`, separate from the window, so other Phosphor apps can use
the same engine.

## Licence

GPL-3.0-or-later. Copyright (C) 2026 Dennis Godowsky. The names and the icon are trademarks: see
[TRADEMARKS.md](TRADEMARKS.md). What it stands on: [THIRD-PARTY.md](THIRD-PARTY.md).
