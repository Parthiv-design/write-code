import argparse
from pathlib import Path
import shutil
import sys

from cli_flags import register_cli_flags
from config import (
    CONFIG_PATH,
    apply_preset,
    get_default_shell,
    get_language_presets,
    load_config,
    save_config,
)
from menu import run_interactive_menu


def build_parser() -> argparse.ArgumentParser:
    presets = get_language_presets()
    parser = argparse.ArgumentParser(
        prog="writecode.py",
        description="Read source code from a file, write it via a C shared library, and optionally run a shell command.",
    )
    return register_cli_flags(parser, list(presets.keys()))


def resolve_conflict_path(raw_target: Path, conflict_mode: str) -> Path:
    """If conflict_mode is 'separate' and file exists, pick stem_1.ext, stem_2.ext, etc."""
    if conflict_mode != "separate" or not raw_target.exists():
        return raw_target

    counter = 1
    while True:
        candidate = raw_target.with_name(f"{raw_target.stem}_{counter}{raw_target.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def build_shell_subprocess(cmd: str, shell_type: str) -> tuple[str | list[str], bool]:
    """Return (popen_cmd, use_shell) for CLI or GUI execution."""
    if shell_type == "cmd":
        return ["cmd.exe", "/c", cmd], False
    elif shell_type == "powershell":
        exe = shutil.which("powershell.exe") or shutil.which("powershell") or "powershell.exe"
        return [exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cmd], False
    elif shell_type == "pwsh":
        exe = shutil.which("pwsh") or "pwsh"
        return [exe, "-NoProfile", "-Command", cmd], False
    return cmd, True


def parse_cli_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.preset:
        args = apply_preset(args, args.preset)

    if args.shell is None:
        args.shell = get_default_shell()

    if args.save_default_shell:
        cfg = load_config()
        cfg["default_shell"] = args.shell
        save_config(cfg)
        print(f"Saved '{args.shell}' as default_shell in {CONFIG_PATH.name}.")

    raw_argv = sys.argv[1:] if argv is None else argv
    if args.menu or len(raw_argv) == 0:
        args = run_interactive_menu(args)

    if not args.file or not args.code_file:
        parser.error("the following arguments are required: -f/--file, -c/--code-file (or use --menu / --preset)")

    return args
