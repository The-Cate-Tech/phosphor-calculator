# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Collect the licence texts of what the packages carry inside Qt and Python (docs/LICENSING.md).

    python3 scripts/update-notices.py        needs the network, git, curl and tar with zstd

Writes licenses/qt/ and licenses/python/, which are kept in this repository so that no package
build has to fetch them. Run it when QT_VERSION or PY_FULL in scripts/pins.sh changes; a test
fails if the versions written here no longer match the pins.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bundle_trim import PY_EXT_DROP  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
# Parts of Qt's source that are not in the libraries shipped: tests, other systems, build tools.
QT_SKIP = re.compile(r"/(tests|examples|util|testlib|testinternal|android|wasm|wintab|cocoa|"
                     r"D3D12MemoryAllocator|gradle|cmake)/|^/cmake/")


def pins() -> dict[str, str]:
    out = subprocess.run(["bash", "-c", f'. "{ROOT}/scripts/pins.sh"; for v in QT_VERSION PY_FULL PBS_RELEASE PBS_URL '
                          'PY_FULL_ARCHIVE PBS_SHA_FULL; do echo "$v=${!v}"; done'],
                         capture_output=True, text=True, check=True).stdout
    return dict(line.split("=", 1) for line in out.splitlines())


def run(*cmd: str) -> None:
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)


def qt(pin: dict[str, str], work: Path) -> None:
    out = ROOT / "licenses" / "qt"
    shutil.rmtree(out, ignore_errors=True)
    (out / "LICENSES").mkdir(parents=True)
    entries = []
    for mod in ("qtbase", "qtsvg"):
        src = work / mod
        run("git", "-c", "advice.detachedHead=false", "clone", "-q", "--depth", "1", "--branch", "v" + pin["QT_VERSION"], "--filter=blob:none", "--sparse",
            f"https://github.com/qt/{mod}.git", str(src))
        run("git", "-C", str(src), "sparse-checkout", "set", "--no-cone", "**/qt_attribution.json", "**/3rdparty/**/LICENSE*",
            "**/3rdparty/**/COPYING*", "**/3rdparty/**/*LICENSE*", "/LICENSES/")
        for f in sorted(src.rglob("qt_attribution.json")):
            rel = f.relative_to(src).as_posix()
            if QT_SKIP.search("/" + rel):
                continue
            data = json.loads(f.read_text(encoding="utf-8"), strict=False)
            for e in data if isinstance(data, list) else [data]:
                files = e.get("LicenseFiles") or ([e["LicenseFile"]] if e.get("LicenseFile") else [])
                texts = [(f.parent / n).read_text(encoding="utf-8", errors="replace") for n in files if (f.parent / n).is_file()]
                for name in re.findall(r"[A-Za-z0-9.+-]+", e.get("LicenseId", "")):
                    lp = src / "LICENSES" / f"{name}.txt"
                    if lp.is_file():
                        shutil.copyfile(lp, out / "LICENSES" / lp.name)
                entries.append((e.get("Name", e.get("Id")), e.get("Version", ""), e.get("LicenseId", ""),
                                e.get("Copyright", ""), f"{mod}/{rel}", texts))
        for name in ("LGPL-3.0-only", "GPL-3.0-only", "Unicode-3.0"):
            lp = src / "LICENSES" / f"{name}.txt"
            if lp.is_file():
                shutil.copyfile(lp, out / "LICENSES" / lp.name)
    if len(entries) < 10 or not (out / "LICENSES/LGPL-3.0-only.txt").is_file():
        raise SystemExit("Qt's notices were not found")
    with (out / "ATTRIBUTIONS.txt").open("w", encoding="utf-8") as fh:
        fh.write(f"Third-party code in Qt {pin['QT_VERSION']} (qtbase, qtsvg)\n\nAs Qt itself records it in its qt_attribution.json "
                 "files. Folders plainly used only in\ntests, build tools or on other systems are left out; a few entries that "
                 "are not compiled\ninto the Linux libraries may remain. Licence texts by SPDX id are in LICENSES/.\n\n")
        for name, version, lic, who, where, texts in sorted(entries, key=lambda x: x[0].lower()):
            who = "\n".join(who) if isinstance(who, list) else who
            fh.write(f"== {name} {version}  ({lic})\n   from {where}\n")
            fh.writelines(f"   {line}\n" for line in who.strip().splitlines())
            fh.writelines("\n" + t.strip() + "\n" for t in texts)
            fh.write("\n")
    print(f"notices: {len(entries)} Qt attributions")


def python(pin: dict[str, str], work: Path) -> None:
    out = ROOT / "licenses" / "python"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    archive = work / "full.tar.zst"
    run("curl", "-fsSL", "--retry", "3", "-o", str(archive), pin["PBS_URL"] + "/" + pin["PY_FULL_ARCHIVE"].replace("+", "%2B"))
    subprocess.run(["sha256sum", "-c", "--quiet", "-"], input=f"{pin['PBS_SHA_FULL']}  {archive}\n", text=True, check=True)
    run("tar", "--zstd", "-xf", str(archive), "-C", str(work), "python/PYTHON.json", "python/licenses")
    info = json.loads((work / "python/PYTHON.json").read_text())
    paths, names = {info["license_path"]}, []
    for ext, variants in sorted(info["build_info"]["extensions"].items()):
        if ext in PY_EXT_DROP or ext.startswith(("_test", "_xxtest", "xx")):
            continue
        v = variants[0]
        paths.update(v.get("license_paths") or [])
        if v.get("licenses"):
            names.append(f"  {ext}: {', '.join(v['licenses'])}")
    for p in sorted(paths):
        shutil.copyfile(work / "python" / p, out / Path(p).name)
    (out / "README.txt").write_text(
        f"CPython {pin['PY_FULL']} ({' / '.join(info['licenses'])}), python-build-standalone release {pin['PBS_RELEASE']}\n\n"
        "Only the RPM and the AppImage carry this Python. The libraries compiled into it:\n\n" + "\n".join(names) + "\n")
    print(f"notices: {len(paths)} Python licence texts")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        qt(pins(), Path(tmp))
        python(pins(), Path(tmp))
