"""Project folder and Scilab lookup. No Qt imports."""

import os
import re
import shutil
import sys
from pathlib import Path

SCILAB_NAMES = ("WScilex.exe", "scilab-CLI.exe")


def project_root() -> Path:
    """Repository root, or the folder that holds the packaged executable."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def _scilab_version(install_dir: Path) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", install_dir.name))


def _installed_scilab_dirs() -> list[Path]:
    """Scilab folders under the Windows program folders, newest first."""
    found: list[Path] = []
    for variable in ("ProgramFiles", "ProgramFiles(x86)"):
        base = os.environ.get(variable)
        if base:
            found.extend(Path(base).glob("scilab-*"))
    return sorted(found, key=_scilab_version, reverse=True)


def find_scilab_exe(configured: str = "") -> str | None:
    """Configured path, then PATH, then standard install folders, then SCI."""
    if configured and Path(configured).is_file():
        return configured
    for name in SCILAB_NAMES:
        found = shutil.which(name)
        if found:
            return found
    folders = _installed_scilab_dirs()
    if os.environ.get("SCI"):
        folders.append(Path(os.environ["SCI"]))
    for folder in folders:
        for name in SCILAB_NAMES:
            exe = folder / "bin" / name
            if exe.is_file():
                return str(exe)
    return None
