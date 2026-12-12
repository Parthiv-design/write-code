import argparse
from pathlib import Path
import platform
import shutil
import subprocess
import sys

PROJECT_DIR = Path(__file__).parent.resolve()
ENTRY_SCRIPT = PROJECT_DIR / "writecode.py"

LOCAL_MODULES = [
    "cleanup",
    "cli_flags",
    "cli_parser",
    "config",
    "console_ui",
    "keyboard_shortcuts",
    "menu",
    "runconsole",
    "snapshot_files",
    "wizard",
    "wizard_pages",
    "wizard_shared",
    "wizard_state",
]


def ensure_pyinstaller() -> None:
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("PyInstaller is not installed. Installing now...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])


def _resolve_default_icon() -> Path | None:
    """Auto-detect icon.ico (Windows/Linux) or icon.icns (macOS) in the project folder."""
    candidates = ["icon.icns", "icon.ico"] if platform.system() == "Darwin" else ["icon.ico", "icon.icns"]
    for name in candidates:
        candidate = PROJECT_DIR / name
        if candidate.is_file():
            return candidate
    return None


def build_executable(
    dist_dir: Path,
    work_dir: Path,
    icon_path: Path | None = None,
    onefile: bool = True,
    windowed: bool = False,
    name: str = "writecode",
    clean: bool = True,
) -> None:
    if not ENTRY_SCRIPT.is_file():
        print(f"Error: Entry script not found at {ENTRY_SCRIPT}", file=sys.stderr)
        sys.exit(1)

    ensure_pyinstaller()

    dist_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    sep = ";" if platform.system() == "Windows" else ":"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        f"--name={name}",
        f"--paths={PROJECT_DIR}",
        f"--distpath={dist_dir}",
        f"--workpath={work_dir}",
        f"--specpath={work_dir}",
        "--onefile" if onefile else "--onedir",
    ]

    if icon_path:
        resolved_icon = icon_path.resolve()
        if not resolved_icon.is_file():
            print(f"Error: Icon file not found at {resolved_icon}", file=sys.stderr)
            sys.exit(1)
        # Set both the OS executable icon and bundle it for tkinter's title bar
        cmd.append(f"--icon={resolved_icon}")
        cmd.extend(["--add-data", f"{resolved_icon}{sep}."])

    if clean:
        cmd.append("--clean")

    cmd.append("--windowed" if windowed else "--console")

    cmd.extend(["--collect-all", "tkinter"])
    for mod in LOCAL_MODULES:
        cmd.extend(["--hidden-import", mod])

    presets_file = PROJECT_DIR / "presets.json"
    if presets_file.is_file():
        cmd.extend(["--add-data", f"{presets_file}{sep}."])

    for ext in (".dll", ".so", ".dylib"):
        lib_file = PROJECT_DIR / f"FileOpen{ext}"
        if lib_file.is_file():
            cmd.extend(["--add-data", f"{lib_file}{sep}."])

    cmd.append(str(ENTRY_SCRIPT))

    print("Running PyInstaller:")
    print(" ", " ".join(cmd))
    print()

    result = subprocess.run(cmd, cwd=PROJECT_DIR)
    if result.returncode != 0:
        print("\nBuild failed.", file=sys.stderr)
        sys.exit(result.returncode)

    ext = ".exe" if platform.system() == "Windows" else ""
    out_path = (
        dist_dir / f"{name}{ext}"
        if onefile
        else dist_dir / name / f"{name}{ext}"
    )

    print(f"\nBuild succeeded! Executable created at:\n  {out_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Build standalone executable for writecode.py using PyInstaller."
    )
    parser.add_argument(
        "-d", "--distpath",
        type=Path,
        default=PROJECT_DIR / "dist",
        help="Destination folder for the final executable (defaults to './dist')",
    )
    parser.add_argument(
        "--workpath",
        type=Path,
        default=PROJECT_DIR / "build",
        help="Temporary build/work folder for PyInstaller (defaults to './build')",
    )
    parser.add_argument(
        "-i", "--icon",
        type=Path,
        default=_resolve_default_icon(),
        help="Path to custom .ico (Windows) or .icns (macOS) icon file",
    )
    parser.add_argument(
        "--onedir",
        action="store_true",
        help="Bundle into a folder instead of a single --onefile executable (starts up faster)",
    )
    parser.add_argument(
        "--windowed",
        action="store_true",
        help="Hide the background console window (GUI-only mode; disables CLI stdout)",
    )
    parser.add_argument(
        "--name",
        default="writecode",
        help="Output executable name without extension (defaults to 'writecode')",
    )
    parser.add_argument(
        "--clean-build-files",
        action="store_true",
        help="Remove the temporary work folder and .spec file after building",
    )
    args = parser.parse_args()

    dist_dir = args.distpath.resolve()
    work_dir = args.workpath.resolve()

    build_executable(
        dist_dir=dist_dir,
        work_dir=work_dir,
        icon_path=args.icon,
        onefile=not args.onedir,
        windowed=args.windowed,
        name=args.name,
        clean=True,
    )

    if args.clean_build_files:
        if work_dir.is_dir():
            shutil.rmtree(work_dir, ignore_errors=True)
        print(f"Cleaned up temporary build folder: {work_dir}")


if __name__ == "__main__":
    main()
