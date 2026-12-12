import argparse
import builtins
import ctypes
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import tkinter as tk

import cleanup
from config import find_shared_library, find_source_file, get_lib_extension
from console_ui import ConfirmDeleteDialog, build_console_widget  # noqa: F401
from snapshot_files import create_snapshot


class _WriteFormat(ctypes.Structure):
    _fields_ = [
        ("code", ctypes.c_char_p),
        ("filename", ctypes.c_char_p),
    ]


class ConsoleRunner:
    """Handles background code writing, shell execution, live output streaming, and cleanup."""

    def __init__(
        self,
        parent: tk.Tk,
        args: argparse.Namespace,
        conflict_mode: str,
        shell_type: str,
        append_cb,
        status_cb,
        done_cb,
    ):
        self.parent = parent
        self.args = args
        self.conflict_mode = conflict_mode
        self.shell_type = shell_type
        self.append_cb = append_cb
        self.status_cb = status_cb
        self.done_cb = done_cb

    def start(self):
        thread = threading.Thread(target=self._worker, daemon=True)
        thread.start()

    def _log(self, msg: str, tag: str | None = None):
        self.parent.after(0, lambda: self.append_cb(msg, tag))

    def _resolve_target_path(self, raw_target: Path) -> Path:
        if self.conflict_mode != "separate" or not raw_target.exists():
            return raw_target

        counter = 1
        while True:
            candidate = raw_target.with_name(f"{raw_target.stem}_{counter}{raw_target.suffix}")
            if not candidate.exists():
                return candidate
            counter += 1

    def _build_subprocess_args(self, cmd: str) -> tuple[str | list[str], bool]:
        if self.shell_type == "cmd":
            return ["cmd.exe", "/c", cmd], False
        elif self.shell_type == "powershell":
            exe = shutil.which("powershell.exe") or shutil.which("powershell") or "powershell.exe"
            return [exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cmd], False
        elif self.shell_type == "pwsh":
            exe = shutil.which("pwsh") or "pwsh"
            return [exe, "-NoProfile", "-Command", cmd], False
        return cmd, True

    def _gui_confirm_delete_batch(self, paths: list[Path], auto_yes: bool) -> list[Path]:
        if auto_yes or not paths:
            return list(paths)
        result: dict[str, list[Path]] = {"approved": []}
        event = threading.Event()

        def ask():
            dlg = ConfirmDeleteDialog(self.parent, paths)
            self.parent.wait_window(dlg)
            result["approved"] = dlg.approved
            event.set()

        self.parent.after(0, ask)
        event.wait()
        return result["approved"]

    def _worker(self):
        orig_print = builtins.print
        orig_confirm = cleanup.confirm_delete_batch

        def gui_print(*values, sep=" ", end="\n", file=None, flush=False):
            text = sep.join(str(v) for v in values) + end
            tag = "error" if file is sys.stderr else None
            self._log(text, tag)

        builtins.print = gui_print
        cleanup.confirm_delete_batch = self._gui_confirm_delete_batch

        success = False
        try:
            source_path = find_source_file(self.args.code_file)
            if not source_path:
                self._log(
                    f"Error: Could not find source file '{self.args.code_file}' anywhere on your hard drive.\n",
                    "error",
                )
                return

            code_bytes = source_path.read_bytes()

            lib_path = find_shared_library(self.args.lib)
            if not lib_path:
                self._log(
                    f"Error: Could not find shared library '{self.args.lib}{get_lib_extension()}' anywhere on your system.\n",
                    "error",
                )
                return

            requested_target = Path(self.args.file).resolve()
            target_file = self._resolve_target_path(requested_target)

            if target_file != requested_target:
                self._log(
                    f"Existing file preserved: '{requested_target.name}' -> writing to '{target_file.name}' instead.\n",
                    "info",
                )

            snapshot = create_snapshot(
                target_file.parent,
                enabled=getattr(self.args, "protect_existing", False),
            )

            cmd = None
            if self.args.run_command:
                cmd = (
                    self.args.run_command
                    .replace("{file}", target_file.name)
                    .replace("{stem}", target_file.stem)
                )

            if self.args.dry_run:
                self._log(f"[DRY-RUN] Shared library: {lib_path}\n", "info")
                self._log(
                    f"[DRY-RUN] Would write {len(code_bytes)} bytes from '{source_path}' -> '{target_file}'\n",
                    "info",
                )
                if cmd:
                    self._log(f"[DRY-RUN] Shell: {self.shell_type}\n", "info")
                    self._log(f"[DRY-RUN] Would run in '{target_file.parent}': {cmd}\n", "cmd")
                if self.args.cleanup or self.args.cleanup_extra:
                    cleanup.cleanup_files(
                        target_file,
                        self.args.cleanup_extra,
                        skip_patterns=self.args.skip_files,
                        snapshot=snapshot,
                        auto_yes=self.args.yes,
                        dry_run=True,
                    )
                success = True
                return

            libc = ctypes.CDLL(str(lib_path))
            libc.write_code.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
            libc.write_code.restype = _WriteFormat

            target_file.parent.mkdir(parents=True, exist_ok=True)

            try:
                libc.write_code(code_bytes, str(target_file).encode("utf-8"))
                self._log(
                    f"Wrote {len(code_bytes)} bytes from '{source_path.name}' -> '{target_file}'\n",
                    "success",
                )

                if cmd:
                    shell_prefix = f"[{self.shell_type}] " if self.shell_type != "default" else ""
                    self._log(f"\n{shell_prefix}> {cmd}\n", "cmd")
                    popen_cmd, use_shell = self._build_subprocess_args(cmd)
                    proc = subprocess.Popen(
                        popen_cmd,
                        shell=use_shell,
                        cwd=target_file.parent,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        bufsize=1,
                    )
                    if proc.stdout:
                        for line in proc.stdout:
                            self._log(line)
                    proc.wait()

                    if proc.returncode != 0:
                        self._log(
                            f"\nProcess exited with error code {proc.returncode}.\n",
                            "error",
                        )
                        return
                    self._log("\nProcess finished successfully (exit code 0).\n", "success")

                success = True
            finally:
                if self.args.cleanup or self.args.cleanup_extra:
                    self._log("\n--- Cleanup ---\n", "info")
                    cleanup.cleanup_files(
                        target_file,
                        self.args.cleanup_extra,
                        skip_patterns=self.args.skip_files,
                        snapshot=snapshot,
                        auto_yes=self.args.yes,
                        dry_run=False,
                    )
        except FileNotFoundError as exc:
            self._log(f"\nShell executable not found: {exc}\n", "error")
        except Exception as exc:
            self._log(f"\nUnexpected error: {exc}\n", "error")
        finally:
            builtins.print = orig_print
            cleanup.confirm_delete_batch = orig_confirm
            self.parent.after(0, lambda: self.done_cb(success))
