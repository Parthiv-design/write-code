import argparse

SHELL_CHOICES = ["default", "cmd", "powershell", "pwsh"]
CONFLICT_CHOICES = ["overwrite", "separate"]


def register_cli_flags(parser: argparse.ArgumentParser, preset_keys: list[str]) -> argparse.ArgumentParser:
    """Register all CLI flags for writecode.py and the Setup Wizard."""
    parser.add_argument(
        "--menu",
        action="store_true",
        help="Launch the interactive Setup Wizard GUI",
    )
    parser.add_argument(
        "-p", "--preset",
        choices=preset_keys,
        default=None,
        help="Auto-fill default filename, run command, shell, and cleanup rules from presets.json",
    )
    parser.add_argument(
        "-c", "--code-file",
        default=None,
        help="Path to the source file containing the code to read",
    )
    parser.add_argument(
        "-f", "--file",
        default=None,
        help="Target output filename WITH extension (e.g., 'output.c', 'script.py', 'app.rs')",
    )
    parser.add_argument(
        "--conflict-mode",
        choices=CONFLICT_CHOICES,
        default="overwrite",
        help="Behavior if target output file exists: 'overwrite' (modify existing) or 'separate' (create stem_1.ext)",
    )
    parser.add_argument(
        "-l", "--lib",
        default="FileOpen",
        help="Shared library name without extension or full path (defaults to 'FileOpen')",
    )
    parser.add_argument(
        "--run-command",
        default=None,
        help="Command to execute after writing. Supports {file} and {stem} placeholders.",
    )
    parser.add_argument(
        "--shell",
        choices=SHELL_CHOICES,
        default=None,
        help="Terminal/shell to execute --run-command ('default', 'cmd', 'powershell', or 'pwsh')",
    )
    parser.add_argument(
        "--save-default-shell",
        action="store_true",
        help="Save the chosen --shell value as 'default_shell' in presets.json",
    )
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="Delete the generated file (and any compiled binary matching {stem}) after execution",
    )
    parser.add_argument(
        "--cleanup-extra",
        nargs="+",
        default=[],
        help="Additional files, directories, or recursive globs to delete (e.g., '{stem}.o', '__pycache__')",
    )
    parser.add_argument(
        "--skip-files",
        nargs="+",
        default=[],
        help="Files, directories, or globs to protect from cleanup (e.g., '{stem}.exe', '*.pdb')",
    )
    parser.add_argument(
        "--protect-existing",
        action="store_true",
        help="Protect all pre-existing files in the target folder so cleanup only removes newly generated files",
    )
    parser.add_argument(
        "-y", "--yes",
        action="store_true",
        help="Skip interactive confirmation prompts when deleting directories during cleanup",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview all file operations and commands without modifying disk or executing anything",
    )
    return parser
