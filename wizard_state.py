from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox, ttk

from config import CONFIG_PATH, save_config
from keyboard_shortcuts import bind_preset_dialog_shortcuts


def apply_window_icon(window: tk.Wm) -> None:
    """Safely apply a custom .ico/.png window icon from PyInstaller _MEIPASS or local folder."""
    search_dirs: list[Path] = []
    if getattr(sys, "frozen", False):
        if hasattr(sys, "_MEIPASS"):
            search_dirs.append(Path(sys._MEIPASS))
        search_dirs.append(Path(sys.executable).parent.resolve())
    search_dirs.append(Path(__file__).parent.resolve())

    # 1. Try .ico files (native on Windows via iconbitmap)
    for folder in search_dirs:
        if not folder.is_dir():
            continue
        ico_files = [folder / "icon.ico", *sorted(folder.glob("*.ico"))]
        for ico in ico_files:
            if ico.is_file():
                try:
                    window.iconbitmap(str(ico))
                    return
                except tk.TclError:
                    pass

    # 2. Fallback to .png via iconphoto (supported on Linux, macOS, and modern Windows)
    for folder in search_dirs:
        if not folder.is_dir():
            continue
        png_files = [folder / "icon.png", *sorted(folder.glob("*.png"))]
        for png in png_files:
            if png.is_file():
                try:
                    img = tk.PhotoImage(file=str(png))
                    window.iconphoto(True, img)
                    window._icon_ref = img  # Prevent garbage collection
                    return
                except tk.TclError:
                    pass


class NewPresetDialog(tk.Toplevel):
    """Modal pop-up form to add a new language preset to presets.json."""

    def __init__(self, parent, config: dict, presets: dict, token_splitter):
        super().__init__(parent)
        self.title("Add a New Language")
        self.geometry("450x310")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)

        self.config_data = config
        self.presets = presets
        self.split_cli_tokens = token_splitter
        self.created_key: str | None = None

        self.var_key = tk.StringVar()
        self.var_label = tk.StringVar()
        self.var_file = tk.StringVar()
        self.var_cmd = tk.StringVar()
        self.var_extra = tk.StringVar()

        body = tk.Frame(self, padx=20, pady=15)
        body.pack(fill="both", expand=True)

        fields = [
            ("Short ID (e.g., ts, zig, lua):", self.var_key),
            ("Language Name (e.g., TypeScript):", self.var_label),
            ("Default Output Filename:", self.var_file),
            ("Command to Run ({file}, {stem}):", self.var_cmd),
            ("Temp Files to Clean Up (optional):", self.var_extra),
        ]

        for row_idx, (label_text, var) in enumerate(fields):
            tk.Label(body, text=label_text, font=("Segoe UI", 9)).grid(row=row_idx, column=0, sticky="w", pady=6)
            entry = tk.Entry(body, textvariable=var, width=30, font=("Segoe UI", 9))
            entry.grid(row=row_idx, column=1, sticky="ew", padx=(10, 0), pady=6)
            if row_idx == 0:
                entry.focus_set()

        body.columnconfigure(1, weight=1)

        btn_bar = tk.Frame(self, pady=10, padx=20)
        btn_bar.pack(fill="x", side="bottom")
        ttk.Button(btn_bar, text="Cancel (Esc)", command=self.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(btn_bar, text="Save Language (Enter)", command=self._save).pack(side="right")

        bind_preset_dialog_shortcuts(self)

    def _save(self):
        key = self.var_key.get().strip().lower()
        if not key:
            messagebox.showerror("Missing Name", "Please enter a short ID for this language.", parent=self)
            return

        self.presets[key] = {
            "label": self.var_label.get().strip() or key.upper(),
            "default_file": self.var_file.get().strip() or f"main.{key}",
            "run_command": self.var_cmd.get().strip() or f"{key} {{file}}",
            "cleanup_extra": self.split_cli_tokens(self.var_extra.get()),
        }
        self.config_data["presets"] = self.presets
        save_config(self.config_data)
        self.created_key = key
        messagebox.showinfo("Saved", f"Added '{key}' to {CONFIG_PATH.name}.", parent=self)
        self.destroy()


class WizardStateMixin:
    """Shared Tk variable setup, step validation, and CLI argument mapping."""

    def _init_wizard_vars(self, args, config: dict, presets: dict):
        initial_preset = args.preset if args.preset in presets else ("c" if "c" in presets else "__custom__")
        saved_shell = getattr(args, "shell", None) or config.get("default_shell", "default") or "default"
        initial_conflict = getattr(args, "conflict_mode", "overwrite") or "overwrite"

        self.var_preset = tk.StringVar(value=initial_preset)
        self.var_code_file = tk.StringVar(value=args.code_file or "")
        self.var_out_file = tk.StringVar(value=args.file or "")
        self.var_conflict_mode = tk.StringVar(value=initial_conflict)
        self.var_lib = tk.StringVar(value=config.get("saved_lib_path") or args.lib or "FileOpen")
        self.var_run_cmd = tk.StringVar(value=args.run_command or "")
        self.var_shell_type = tk.StringVar(value=saved_shell)
        self.var_cleanup = tk.BooleanVar(value=bool(args.cleanup or args.cleanup_extra))
        self.var_protect_existing = tk.BooleanVar(value=bool(getattr(args, "protect_existing", False)))
        self.var_cleanup_extra = tk.StringVar(value=" ".join(args.cleanup_extra))
        self.var_skip_custom = tk.StringVar(value=" ".join(args.skip_files))
        self.var_auto_yes = tk.BooleanVar(value=bool(args.yes))
        self.var_dry_run = tk.BooleanVar(value=bool(args.dry_run))
        self.skip_checkbox_vars: dict[str, tk.BooleanVar] = {}

    def _sync_skip_checkboxes(self):
        if not self.skip_checkbox_vars:
            return
        checked = [name for name, var in self.skip_checkbox_vars.items() if var.get()]
        manual = self.split_cli_tokens(self.var_skip_custom.get())
        merged = list(dict.fromkeys([*checked, *manual]))
        self.var_skip_custom.set(" ".join(merged))

    def _validate_and_commit_step(self) -> bool:
        step = self.current_step
        if step == 0:
            choice = self.var_preset.get()
            if choice != "__custom__" and choice in self.presets:
                preset = self.presets[choice]
                if not self.var_out_file.get().strip():
                    self.var_out_file.set(preset.get("default_file", ""))
                if not self.var_run_cmd.get().strip():
                    self.var_run_cmd.set(preset.get("run_command", ""))
                if preset.get("shell") in {"default", "cmd", "powershell", "pwsh"}:
                    self.var_shell_type.set(preset["shell"])
                extra = preset.get("cleanup_extra", [])
                if not self.var_cleanup_extra.get().strip() and extra:
                    self.var_cleanup_extra.set(" ".join(extra))
                    self.var_cleanup.set(True)

        elif step == 1:
            if not self.var_code_file.get().strip():
                messagebox.showerror(
                    "Missing Source File",
                    "Please click 'Browse...' to select your source code file.",
                    parent=self,
                )
                return False
            out_val = self.var_out_file.get().strip()
            if not out_val:
                messagebox.showerror(
                    "Missing Output File",
                    "Please enter an output filename (for example: main.c or script.py).",
                    parent=self,
                )
                return False
            if not Path(out_val).suffix:
                messagebox.showerror(
                    "File Extension Required",
                    "Please include a file extension in the output filename (e.g., '.c', '.py', '.js').",
                    parent=self,
                )
                return False

        return True

    def _commit_args(self):
        self._sync_skip_checkboxes()
        preset_choice = self.var_preset.get()
        self.args.preset = None if preset_choice == "__custom__" else preset_choice
        self.args.code_file = self.var_code_file.get().strip()
        self.args.file = self.var_out_file.get().strip()
        self.args.conflict_mode = self.var_conflict_mode.get()
        self.args.lib = self.var_lib.get().strip() or "FileOpen"
        self.args.run_command = self.var_run_cmd.get().strip() or None
        self.args.shell = self.var_shell_type.get()
        self.args.cleanup = self.var_cleanup.get()
        self.args.protect_existing = self.var_protect_existing.get()
        self.args.cleanup_extra = self.split_cli_tokens(self.var_cleanup_extra.get()) if self.args.cleanup else []
        self.args.skip_files = self.split_cli_tokens(self.var_skip_custom.get()) if self.args.cleanup else []
        self.args.yes = self.var_auto_yes.get()
        self.args.dry_run = self.var_dry_run.get()
