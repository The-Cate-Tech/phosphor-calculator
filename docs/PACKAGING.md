# Packaging

| package | for | carries its own Python and Qt | built by |
|---|---|---|---|
| RPM | RHEL, Rocky, AlmaLinux 10; Fedora | yes | `make rpm` |
| AppImage | x86_64 desktops with glibc 2.34 or newer | yes | `make appimage` |
| Flatpak | anything with Flatpak | on the Freedesktop 25.08 runtime | `make flatpak` |
| .deb | Debian 13 and newer | no, uses Debian's | `make deb` |
| Arch PKGBUILD | Arch | no, uses Arch's | `make arch` |
| source, and source with everything it needs | building it yourself, offline too | | `make tarballs` |

Why they differ: D31 in [DECISIONS.md](DECISIONS.md).

## A release, on Rocky 10

The suite's `phosphor-release phosphor-calculator` does all of it from a clean clone and puts the
files on a draft release. By hand:

```bash
make deps
make test
make packages
```

Files land in `dist/`. `make deps` is the only step that asks for your password. The .deb needs
`dpkg-deb`, which on Rocky is in EPEL (`sudo dnf install dpkg`); without it, `make tarballs` skips
the .deb and says so. The Flatpak needs the builder once: `flatpak install --user flathub org.flatpak.Builder`.

## How it works

1. `scripts/fetch-vendor.sh` downloads Python and the Python packages into `vendor/`, checking each
   against a SHA-256 kept in this repository. **The only step that uses the network.** (The Flatpak
   lists the same files and hashes in its manifest; a test compares them.)
2. `scripts/build-bundle.sh` turns `vendor/` into one folder with a launcher, removes what the app
   never loads, adds the licences, and runs the self-test.
3. The RPM puts that folder in `/usr/lib64/phosphor-calculator`; the AppImage wraps it.

Every package gets its menu entry, store listing and icons from `scripts/install-data.sh`, and
every package build ends with `--selftest`.

## Changing a version

- The calculator: `src/phosphor_calculator/__init__.py`, `src/phosphor_math/__init__.py`,
  `pyproject.toml`, the spec, the PKGBUILD, the store listing, the changelog and the README's
  install commands. A test fails if they disagree.
- Python or Qt: `scripts/pins.sh`, `packaging/bundle-requirements.txt`, the Flatpak manifest and
  the spec's `bundled(...)` lines. Then run `python3 scripts/update-notices.py`, and
  `scripts/check-libs.sh BUNDLE` to compare its list with the spec's `Requires`.

## Not done

- The packages are not signed by this repository. `SHA256SUMS` is published beside them.
- x86_64 only for the RPM, AppImage and Flatpak. The .deb and the Arch package have no compiled
  parts of their own.
