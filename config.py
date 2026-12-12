import argparse
import json
import os
from pathlib import Path
import platform
import string
import sys

def get_bundle_dir() -> Path:
    """Return the PyInstaller bundle directory when frozen, or the script folder otherwise."""
    if getattr(sys, "frozen", False):
        if hasattr(sys, "_MEIPASS"):
            return Path(sys._MEIPASS).resolve()
        return Path(sys.executable).parent.resolve()
    return Path(__file__).parent.resolve()

def get_user_config_dir() -> Path:
    """Return the standard per-user application data directory across Windows, macOS, and Linux."""
    system = platform.system()
    if system == "Windows":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        cfg_dir = base / "WriteCode"
    elif system == "Darwin":
        cfg_dir = Path.home() / "Library" / "Application Support" / "WriteCode"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        cfg_dir = base / "writecode"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    return cfg_dir

CONFIG_PATH = get_user_config_dir() / "presets.json"

def get_lib_extension() -> str:
    system = platform.system()
    if system == "Windows":
        return ".dll"
    elif system == "Darwin":
        return ".dylib"
    return ".so"

def get_default_config() -> dict:
    is_win = platform.system() == "Windows"
    exe = "{stem}.exe" if is_win else "./{stem}"
    out_exe = "{stem}.exe" if is_win else "{stem}"

    return {
        "default_lib": "FileOpen",
        "saved_lib_path": "",
        "default_shell": "default",
        "presets": {
            "c": {
                "label": "C (gcc)",
                "default_file": "main.c",
                "run_command": f"gcc {{file}} -o {out_exe} && {exe}",
                "cleanup_extra": ["{stem}.o", "{stem}.obj", "{stem}.pdb", "{stem}.ilk"],
            },
            "cpp": {
                "label": "C++ (g++)",
                "default_file": "main.cpp",
                "run_command": f"g++ {{file}} -o {out_exe} && {exe}",
                "cleanup_extra": ["{stem}.o", "{stem}.obj", "{stem}.pdb", "{stem}.ilk"],
            },
            "python": {
                "label": "Python",
                "default_file": "script.py",
                "run_command": f"{sys.executable} {{file}}",
                "cleanup_extra": ["**/__pycache__"],
            },
            "js": {
                "label": "JavaScript (Node.js)",
                "default_file": "app.js",
                "run_command": "node {file}",
                "cleanup_extra": [],
            },
            "java": {
                "label": "Java (javac + java)",
                "default_file": "Main.java",
                "run_command": "javac {file} && java {stem}",
                "cleanup_extra": ["{stem}.class", "{stem}$*.class"],
            },
            "rust": {
                "label": "Rust (rustc)",
                "default_file": "main.rs",
                "run_command": f"rustc {{file}} && {exe}",
                "cleanup_extra": ["{stem}.pdb", "{stem}.dSYM"],
            },
            "go": {
                "label": "Go (go run)",
                "default_file": "main.go",
                "run_command": "go run {file}",
                "cleanup_extra": [],
            },
        },
    }

def load_config() -> dict:
    if not CONFIG_PATH.exists():
        default_cfg = get_default_config()
        save_config(default_cfg)
        return default_cfg

    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        defaults = get_default_config()
        for k, v in defaults.items():
            data.setdefault(k, v)
        return data
    except (json.JSONDecodeError, OSError) as e:
        print(f"Warning: Could not read {CONFIG_PATH.name} ({e}); using built-in defaults.", file=sys.stderr)
        return get_default_config()

def save_config(config: dict) -> None:
    try:
        CONFIG_PATH.write_text(json.dumps(config, indent=2), encoding="utf-8")
    except OSError as e:
        print(f"Warning: Could not save {CONFIG_PATH.name}: {e}", file=sys.stderr)

def get_language_presets() -> dict[str, dict]:
    return load_config().get("presets", {})

def get_default_shell() -> str:
    shell = load_config().get("default_shell", "default")
    return shell if shell in {"default", "cmd", "powershell", "pwsh"} else "default"

def apply_preset(args: argparse.Namespace, preset_key: str) -> argparse.Namespace:
    presets = get_language_presets()
    preset = presets[preset_key]

    if not args.file:
        args.file = preset.get("default_file")
    if args.run_command is None:
        args.run_command = preset.get("run_command")
    if not args.cleanup_extra:
        args.cleanup_extra = list(preset.get("cleanup_extra", []))
    if getattr(args, "shell", None) is None and preset.get("shell") in {"default", "cmd", "powershell", "pwsh"}:
        args.shell = preset["shell"]
    return args

def _get_all_drive_roots() -> list[Path]:
    """Return all mounted drive roots (e.g., C:\\, D:\\ on Windows, or / on Unix)."""
    if platform.system() == "Windows":
        drives: list[Path] = []
        for letter in string.ascii_uppercase:
            root = Path(f"{letter}:\\")
            if root.exists():
                drives.append(root)
        return drives or [Path("C:\\")]
    return [Path("/")]

def _walk_find_file(root: Path, filename: str, skip_dirs: set[str]) -> Path | None:
    """Fast os.walk search that prunes system/cache directories instead of descending into them."""
    target_lower = filename.lower()
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, onerror=lambda _e: None):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs and not d.startswith("$")]
        for f in filenames:
            if f.lower() == target_lower:
                candidate = Path(dirpath) / f
                if candidate.is_file():
                    return candidate.resolve()
    return None

def find_source_file(file_input: str) -> Path | None:
    """Locate the source code file directly, in common user folders, or across the entire hard drive."""
    raw_path = Path(file_input).expanduser()

    # 1. Exact path or relative to current working directory / app directory
    if raw_path.is_file():
        return raw_path.resolve()

    app_candidate = get_app_dir() / raw_path
    if app_candidate.is_file():
        return app_candidate.resolve()

    target_name = raw_path.name
    home = Path.home()

    # 2. Check common user folders first (Desktop, Documents, Downloads, Home)
    quick_dirs = [
        Path.cwd().resolve(),
        get_app_dir(),
        get_bundle_dir(),
        home / "Desktop",
        home / "Documents",
        home / "Downloads",
        home,
    ]
    for folder in dict.fromkeys(quick_dirs):
        candidate = folder / target_name
        if candidate.is_file():
            resolved = candidate.resolve()
            print(f"Found source file at: {resolved}")
            return resolved

    skip_dirs = {
        "Windows", "Program Files", "Program Files (x86)", "ProgramData", "System Volume Information",
        "$Recycle.Bin", "Recovery", "PerfLogs", "AppData", "Library", "System", "Volumes", "proc",
        "sys", "dev", "run", ".cache", ".git", "node_modules", "__pycache__", ".venv", "venv",
    }

    # 3. Search user's entire Home directory tree
    print(f"Searching your user folders for '{target_name}'...")
    found = _walk_find_file(home, target_name, skip_dirs)
    if found:
        print(f"Found source file at: {found}")
        return found

    # 4. Search across every mounted drive on the entire hard drive (C:\, D:\, etc.)
    print(f"Searching entire hard drive for '{target_name}'...")
    for drive_root in _get_all_drive_roots():
        found = _walk_find_file(drive_root, target_name, skip_dirs)
        if found:
            print(f"Found source file at: {found}")
            return found

    return None

def find_shared_library(lib_input: str) -> Path | None:
    """Locate the shared library anywhere on the computer."""
    lib_ext = get_lib_extension()
    raw_path = Path(lib_input)
    target_name = raw_path.name if raw_path.suffix == lib_ext else f"{raw_path.name}{lib_ext}"

    # 1. Direct path check
    direct = raw_path if raw_path.suffix == lib_ext else raw_path.with_suffix(lib_ext)
    if direct.is_file():
        return direct.resolve()

    # 2. Cached path from presets.json
    config = load_config()
    saved_str = config.get("saved_lib_path", "")
    if saved_str:
        saved_path = Path(saved_str)
        if saved_path.is_file() and saved_path.name.lower() == target_name.lower():
            return saved_path.resolve()

    # 3. Fast search in app dir, cwd, parent dirs, and system PATH
    search_dirs: list[Path] = [
        get_app_dir(),
        get_bundle_dir(),
        Path.cwd().resolve(),
        *Path.cwd().resolve().parents[:3],
    ]
    for env_dir in os.environ.get("PATH", "").split(os.pathsep):
        if env_dir:
            search_dirs.append(Path(env_dir))

    for directory in dict.fromkeys(search_dirs):
        candidate = directory / target_name
        if candidate.is_file():
            resolved = candidate.resolve()
            config["saved_lib_path"] = str(resolved)
            save_config(config)
            return resolved

    skip_dirs = {
        "Windows", "Program Files", "Program Files (x86)", "ProgramData", "System Volume Information",
        "$Recycle.Bin", "AppData", "Library", ".cache", ".git", "node_modules", "__pycache__", ".venv", "venv",
    }

    # 4. Search user's home directory, then entire hard drive
    print(f"Searching your computer for '{target_name}'...")
    for root in [Path.home(), *_get_all_drive_roots()]:
        found = _walk_find_file(root, target_name, skip_dirs)
        if found:
            print(f"Found library at: {found} (cached in {CONFIG_PATH.name})")
            config["saved_lib_path"] = str(found)
            save_config(config)
            return found

    return None
