"""Build a no-admin Windows zip with embeddable Python and the Option Terminal."""

from __future__ import annotations

import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = Path(__file__).resolve().parent
CACHE = WINDOWS / "cache"
STAGE = WINDOWS / "dist" / "OptionTerminal-Windows"
PYTHON_VERSION = "3.12.10"
PYTHON_ZIP = f"python-{PYTHON_VERSION}-embed-amd64.zip"
PYTHON_URL = f"https://www.python.org/ftp/python/{PYTHON_VERSION}/{PYTHON_ZIP}"


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and dest.stat().st_size > 0:
        return
    print(f"Downloading {url}")
    urllib.request.urlretrieve(url, dest)


def unzip(src: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(src) as archive:
        archive.extractall(dest)


def enable_site(python_dir: Path) -> None:
    pth_files = list(python_dir.glob("python*._pth"))
    if not pth_files:
        raise SystemExit("Embeddable Python is missing python*._pth")
    pth = pth_files[0]
    pth.write_text(
        "\n".join(
            [
                "python312.zip",
                ".",
                "Lib\\site-packages",
                "..\\backend",
                "import site",
                "",
            ]
        ),
        encoding="utf-8",
    )


def install_wheels(python_dir: Path) -> None:
    wheels = CACHE / "wheels"
    wheels.mkdir(parents=True, exist_ok=True)
    subprocess.check_call(
        [
            sys.executable,
            "-m",
            "pip",
            "download",
            "-r",
            str(WINDOWS / "requirements-portable.txt"),
            "-d",
            str(wheels),
            "--platform",
            "win_amd64",
            "--python-version",
            "3.12",
            "--only-binary=:all:",
        ]
    )
    site = python_dir / "Lib" / "site-packages"
    site.mkdir(parents=True, exist_ok=True)
    for wheel in sorted(wheels.glob("*.whl")):
        with zipfile.ZipFile(wheel) as archive:
            archive.extractall(site)


def copy_app() -> None:
    backend = STAGE / "backend" / "app"
    if backend.exists():
        shutil.rmtree(backend)
    shutil.copytree(ROOT / "backend" / "app", backend, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    dist = ROOT / "frontend" / "dist"
    if not (dist / "index.html").is_file():
        raise SystemExit("Build the frontend first: cd option-terminal/frontend && npm run build")
    target = STAGE / "frontend" / "dist"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(dist, target)
    bat = (WINDOWS / "Start Option Terminal.bat").read_text(encoding="utf-8")
    (STAGE / "Start Option Terminal.bat").write_bytes(bat.replace("\r\n", "\n").replace("\n", "\r\n").encode("ascii"))
    shutil.copy2(WINDOWS / "START HERE.txt", STAGE / "START HERE.txt")
    shutil.copy2(ROOT / "WINDOWS.md", STAGE / "WINDOWS.md")


def zip_stage(zip_path: Path) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in STAGE.rglob("*"):
            if path.is_file():
                archive.write(path, Path("OptionTerminal-Windows") / path.relative_to(STAGE))


def main() -> None:
    zip_path = Path(sys.argv[1]) if len(sys.argv) > 1 else WINDOWS / "dist" / "OptionTerminal-Windows.zip"
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    python_zip = CACHE / PYTHON_ZIP
    download(PYTHON_URL, python_zip)
    python_dir = STAGE / "python"
    unzip(python_zip, python_dir)
    enable_site(python_dir)
    install_wheels(python_dir)
    copy_app()
    zip_stage(zip_path)
    print(f"Wrote {zip_path}")


if __name__ == "__main__":
    main()
