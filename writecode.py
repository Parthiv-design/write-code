import ctypes
from pathlib import Path
import subprocess
import sys

from cleanup import cleanup_files
from cli_parser import build_shell_subprocess, parse_cli_args, resolve_conflict_path
from config import find_shared_library, find_source_file, get_lib_extension
from snapshot_files import create_snapshot

class WriteFormat(ctypes.Structure):
    _fields_ = [
        ("code", ctypes.c_char_p),
        ("filename", ctypes.c_char_p),
    ]

def main():
    args = parse_cli_args()

    # 1. Locate and read source code file (searches local folders and entire hard drive if needed)
    source_path = find_source_file(args.code_file)
    if not source_path:
        print(f"Error: Could not find source file '{args.code_file}' anywhere on your hard drive.", file=sys.stderr)
        sys.exit(1)

    code_bytes = source_path.read_bytes()

    # 2. Locate shared library anywhere on the computer
    lib_path = find_shared_library(args.lib)
    if not lib_path:
        print(f"Error: Could not find shared library '{args.lib}{get_lib_extension()}' anywhere on your system.", file=sys.stderr)
        sys.exit(1)

    # 3. Validate target file path & apply conflict mode
    requested_target = Path(args.file).resolve()
    if not requested_target.suffix:
        print("Error: Please include a file extension in -f / --file (e.g., 'myfile.py').", file=sys.stderr)
        sys.exit(1)

    target_file = resolve_conflict_path(requested_target, args.conflict_mode)
    if target_file != requested_target:
        print(f"Existing file preserved: '{requested_target.name}' -> writing to '{target_file.name}' instead.")

    snapshot = create_snapshot(target_file.parent, enabled=args.protect_existing)

    cmd = None
    if args.run_command:
        cmd = (
            args.run_command
            .replace("{file}", target_file.name)
            .replace("{stem}", target_file.stem)
        )

    if args.dry_run:
        print(f"[DRY-RUN] Shared library: {lib_path}")
        print(f"[DRY-RUN] Would write {len(code_bytes)} bytes from '{source_path}' -> '{target_file}'")
        if cmd:
            print(f"[DRY-RUN] Shell: {args.shell}")
            print(f"[DRY-RUN] Would run in '{target_file.parent}': {cmd}")
        if args.cleanup or args.cleanup_extra:
            cleanup_files(
                target_file,
                args.cleanup_extra,
                skip_patterns=args.skip_files,
                snapshot=snapshot,
                auto_yes=args.yes,
                dry_run=True,
            )
        return

    # 4. Load shared library and write code
    libc = ctypes.CDLL(str(lib_path))
    libc.write_code.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    libc.write_code.restype = WriteFormat

    target_file.parent.mkdir(parents=True, exist_ok=True)

    try:
        libc.write_code(code_bytes, str(target_file).encode("utf-8"))
        print(f"Wrote {len(code_bytes)} bytes from '{source_path.name}' -> '{target_file}'")

        # 5. Execute command
        if cmd:
            shell_prefix = f"[{args.shell}] " if args.shell != "default" else ""
            print(f"Running {shell_prefix}: {cmd}")
            popen_cmd, use_shell = build_shell_subprocess(cmd, args.shell)
            run_res = subprocess.run(
                popen_cmd,
                shell=use_shell,
                cwd=target_file.parent,
                text=True,
            )
            if run_res.returncode != 0:
                sys.exit(run_res.returncode)
    finally:
        if args.cleanup or args.cleanup_extra:
            cleanup_files(
                target_file,
                args.cleanup_extra,
                skip_patterns=args.skip_files,
                snapshot=snapshot,
                auto_yes=args.yes,
                dry_run=False,
            )

if __name__ == "__main__":
    main()
