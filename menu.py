import argparse
from pathlib import Path
import platform
import shlex
import sys

from cli_flags import CONFLICT_CHOICES, SHELL_CHOICES
from config import apply_preset, load_config

try:
    from wizard import WriteCodeWizard

    HAS_GUI_WIZARD = True
except ImportError:
    HAS_GUI_WIZARD = False


def split_cli_tokens(raw: str) -> list[str]:
    """Cross-platform string splitter that preserves Windows backslashes."""
    if not raw or not raw.strip():
        return []
    is_posix = platform.system() != "Windows"
    tokens = shlex.split(raw, posix=is_posix)
    return [t.strip("\"'") for t in tokens if t.strip("\"'")]


def _get_existing_dir_items(target_file_str: str) -> list[str]:
    """List existing files/folders in the target directory so the user can check items to skip."""
    if not target_file_str:
        return []
    target_dir = Path(target_file_str).resolve().parent
    if not target_dir.is_dir():
        return []
    return sorted(p.name for p in target_dir.iterdir())[:50]


def _fallback_prompt(
    prompt: str, default: str | None = None, required: bool = False
) -> str:
    while True:
        suffix = f" [{default}]" if default else ""
        val = input(f"{prompt}{suffix}: ").strip()
        if not val and default is not None:
            return default
        if val or not required:
            return val
        print("  -> Required.")


def _fallback_confirm(prompt: str, default: bool = False) -> bool:
    hint = "Y/n" if default else "y/N"
    ans = input(f"{prompt} [{hint}]: ").strip().lower()
    return default if not ans else ans in {"y", "yes"}


def _fallback_ui(args: argparse.Namespace, presets: dict) -> argparse.Namespace:
    while True:
        print("=== writecode.py Setup Wizard ===")
        preset_keys = list(presets.keys())
        for idx, k in enumerate(preset_keys, 1):
            print(f"  {idx}. {k:<8} - {presets[k].get('label', k)}")
        print("  0. custom")

        choice = _fallback_prompt(
            "Select preset", default=args.preset or "0"
        ).lower()
        if choice.isdigit() and 1 <= int(choice) <= len(preset_keys):
            args.preset = preset_keys[int(choice) - 1]
            args = apply_preset(args, args.preset)
        elif choice in presets:
            args.preset = choice
            args = apply_preset(args, choice)

        args.code_file = _fallback_prompt(
            "Source code file", default=args.code_file, required=True
        )
        args.file = _fallback_prompt(
            "Target output file", default=args.file, required=True
        )
        conflict_choice = _fallback_prompt(
            f"If output file exists ({' / '.join(CONFLICT_CHOICES)})",
            default=getattr(args, "conflict_mode", "overwrite") or "overwrite",
        ).lower()
        if conflict_choice in CONFLICT_CHOICES:
            args.conflict_mode = conflict_choice

        args.lib = _fallback_prompt(
            "Shared library", default=args.lib or "FileOpen", required=True
        )
        cmd = _fallback_prompt("Run command", default=args.run_command or "")
        args.run_command = cmd or None
        if args.run_command:
            shell_choice = _fallback_prompt(
                f"Shell ({' / '.join(SHELL_CHOICES)})",
                default=getattr(args, "shell", "default") or "default",
            ).lower()
            if shell_choice in SHELL_CHOICES:
                args.shell = shell_choice

        args.cleanup = _fallback_confirm(
            "Clean up after running?",
            default=args.cleanup or bool(args.preset),
        )
        if args.cleanup or args.cleanup_extra:
            args.protect_existing = _fallback_confirm(
                "Protect all pre-existing files (only delete newly generated files)?",
                default=getattr(args, "protect_existing", False),
            )
            extra = _fallback_prompt(
                "Extra cleanup globs", default=" ".join(args.cleanup_extra)
            )
            args.cleanup_extra = split_cli_tokens(extra)
            skip = _fallback_prompt(
                "Additional files/globs to skip during cleanup",
                default=" ".join(args.skip_files),
            )
            args.skip_files = split_cli_tokens(skip)
            if args.cleanup_extra:
                args.yes = _fallback_confirm(
                    "Auto-confirm directory deletions without prompting?",
                    default=args.yes,
                )

        args.dry_run = _fallback_confirm(
            "Dry run only?", default=args.dry_run
        )

        if _fallback_confirm("Proceed with these settings?", default=True):
            return args


def run_interactive_menu(args: argparse.Namespace) -> argparse.Namespace:
    config = load_config()
    presets = config.get("presets", {})

    if not HAS_GUI_WIZARD:
        print(
            "[Tip: tkinter is not installed; falling back to terminal prompts]\n"
        )
        return _fallback_ui(args, presets)

    wizard = WriteCodeWizard(
        args=args,
        config=config,
        presets=presets,
        token_splitter=split_cli_tokens,
        dir_lister=_get_existing_dir_items,
    )
    wizard.mainloop()

    if not wizard.submitted:
        sys.exit(0)

    return wizard.args
