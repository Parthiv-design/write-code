import tkinter as tk
from tkinter import messagebox, ttk

from config import CONFIG_PATH, save_config
from runconsole import build_console_widget
from wizard_shared import WizardCoreMixin


class WizardPagesMixin(WizardCoreMixin):
    """Step 3 (Run, Cleanup, Shell Advanced Features & Summary) + Live Console view."""

    def _page_run_and_review(self):
        tk.Label(
            self.content,
            text="Run & Cleanup Options",
            font=("Segoe UI", 11, "bold"),
            bg="white",
            fg="#0f172a",
        ).pack(anchor="w", pady=(2, 8))

        tk.Label(
            self.content,
            text="Command to Run After Writing (leave blank to only write the file):",
            font=("Segoe UI", 9, "bold"),
            bg="white",
        ).pack(anchor="w")
        ttk.Entry(self.content, textvariable=self.var_run_cmd, font=("Consolas", 9)).pack(fill="x", pady=(2, 8))

        row_opts = tk.Frame(self.content, bg="white")
        row_opts.pack(fill="x", pady=(0, 8))

        tk.Checkbutton(
            row_opts,
            text="Delete generated & temporary files after running",
            variable=self.var_cleanup,
            font=("Segoe UI", 9),
            bg="white",
            activebackground="white",
            command=self._refresh_summary_box,
        ).pack(side="left")

        self.btn_adv_features = ttk.Button(
            row_opts, text="Advanced Features ▾", command=self._toggle_advanced_features
        )
        self.btn_adv_features.pack(side="right")

        self.adv_panel = tk.Frame(self.content, bg="#f8fafc", bd=1, relief="solid", padx=12, pady=8)

        # 1. Terminal / Shell selector + Save Default
        shell_hdr = tk.Frame(self.adv_panel, bg="#f8fafc")
        shell_hdr.pack(fill="x")
        tk.Label(
            shell_hdr,
            text="Terminal / Shell to Execute Command:",
            font=("Segoe UI", 8, "bold"),
            bg="#f8fafc",
        ).pack(side="left")

        ttk.Button(
            shell_hdr,
            text="Save as Default",
            command=self._save_default_shell,
        ).pack(side="right")

        shell_row = tk.Frame(self.adv_panel, bg="#f8fafc")
        shell_row.pack(fill="x", pady=(2, 6))

        shell_options = [
            ("System Default", "default"),
            ("Command Prompt (cmd.exe)", "cmd"),
            ("Windows PowerShell", "powershell"),
            ("PowerShell 7 (pwsh)", "pwsh"),
        ]
        for label, val in shell_options:
            tk.Radiobutton(
                shell_row,
                text=label,
                variable=self.var_shell_type,
                value=val,
                bg="#f8fafc",
                activebackground="#f8fafc",
                font=("Segoe UI", 8),
                command=self._refresh_summary_box,
            ).pack(side="left", padx=(0, 8))

        # 2. Extra Cleanup Globs
        tk.Label(
            self.adv_panel,
            text="Extra Temp Files / Globs to Delete (e.g., '{stem}.o *.pdb'):",
            font=("Segoe UI", 8, "bold"),
            bg="#f8fafc",
        ).pack(anchor="w")
        ttk.Entry(self.adv_panel, textvariable=self.var_cleanup_extra, font=("Segoe UI", 8)).pack(
            fill="x", pady=(2, 6)
        )

        # 3. Existing Directory Items Checklist for Skip Files
        tk.Label(
            self.adv_panel,
            text="Protect / Skip Existing Files in Target Folder:",
            font=("Segoe UI", 8, "bold"),
            bg="#f8fafc",
        ).pack(anchor="w")

        existing_items = self.get_existing_dir_items(self.var_out_file.get())
        current_skips = set(self.split_cli_tokens(self.var_skip_custom.get()))
        self.skip_checkbox_vars.clear()

        box = tk.Frame(self.adv_panel, bg="white", bd=1, relief="solid", height=65)
        box.pack(fill="x", pady=(2, 6))
        box.pack_propagate(False)

        if existing_items:
            canvas = tk.Canvas(box, bg="white", highlightthickness=0)
            sb = ttk.Scrollbar(box, orient="vertical", command=canvas.yview)
            inner = tk.Frame(canvas, bg="white")
            inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
            canvas.create_window((0, 0), window=inner, anchor="nw")
            canvas.configure(yscrollcommand=sb.set)
            canvas.pack(side="left", fill="both", expand=True, padx=4, pady=2)
            sb.pack(side="right", fill="y")

            for item in existing_items:
                v = tk.BooleanVar(value=(item in current_skips))
                self.skip_checkbox_vars[item] = v
                tk.Checkbutton(
                    inner, text=item, variable=v, bg="white", activebackground="white", font=("Segoe UI", 8)
                ).pack(anchor="w")
        else:
            tk.Label(
                box,
                text="(Target folder is empty or will be created on run)",
                fg="#64748b",
                bg="white",
                font=("Segoe UI", 8),
            ).pack(anchor="w", padx=8, pady=6)

        # 4. Manual Skip Patterns
        tk.Label(
            self.adv_panel,
            text="Additional Protected File Patterns (space-separated):",
            font=("Segoe UI", 8, "bold"),
            bg="#f8fafc",
        ).pack(anchor="w")
        ttk.Entry(self.adv_panel, textvariable=self.var_skip_custom, font=("Segoe UI", 8)).pack(
            fill="x", pady=(2, 6)
        )

        # 5. Auto-Yes & Dry-Run checkboxes
        sub_checks = tk.Frame(self.adv_panel, bg="#f8fafc")
        sub_checks.pack(fill="x")
        tk.Checkbutton(
            sub_checks,
            text="Auto-confirm all cleanup deletions (-y)",
            variable=self.var_auto_yes,
            bg="#f8fafc",
            activebackground="#f8fafc",
            font=("Segoe UI", 8),
        ).pack(side="left")
        tk.Checkbutton(
            sub_checks,
            text="Dry-Run preview only (do not modify disk)",
            variable=self.var_dry_run,
            bg="#f8fafc",
            activebackground="#f8fafc",
            font=("Segoe UI", 8),
            command=self._refresh_summary_box,
        ).pack(side="right")

        # Summary Preview Box
        self.lbl_summary_hdr = tk.Label(
            self.content,
            text="Ready Summary:",
            font=("Segoe UI", 9, "bold"),
            bg="white",
        )
        self.lbl_summary_hdr.pack(anchor="w", pady=(4, 2))

        self.txt_summary = tk.Text(
            self.content,
            height=6,
            font=("Consolas", 9),
            bg="#f8fafc",
            fg="#0f172a",
            padx=10,
            pady=8,
            bd=1,
            relief="solid",
        )
        self.txt_summary.pack(fill="both", expand=True)
        self._refresh_summary_box()

    def _save_default_shell(self):
        chosen = self.var_shell_type.get()
        self.config_data["default_shell"] = chosen
        save_config(self.config_data)
        messagebox.showinfo(
            "Default Shell Saved",
            f"Saved '{chosen}' as your default shell in {CONFIG_PATH.name}.",
            parent=self,
        )

    def _toggle_advanced_features(self):
        if self.adv_features_visible:
            self.adv_panel.pack_forget()
            self.btn_adv_features.config(text="Advanced Features ▾")
            self.geometry("620x460")
            self.adv_features_visible = False
        else:
            self.adv_panel.pack(fill="x", pady=(0, 8), before=self.lbl_summary_hdr)
            self.btn_adv_features.config(text="Advanced Features ▴")
            self.geometry("620x725")
            self.adv_features_visible = True

    def _refresh_summary_box(self):
        if not hasattr(self, "txt_summary"):
            return
        preset_name = self.var_preset.get() if self.var_preset.get() != "__custom__" else "Custom"
        conflict_desc = (
            "Create separate copy (keep original)"
            if self.var_conflict_mode.get() == "separate"
            else "Overwrite existing file"
        )
        shell_names = {
            "default": "System Default",
            "cmd": "Command Prompt (cmd.exe)",
            "powershell": "Windows PowerShell",
            "pwsh": "PowerShell 7 (pwsh)",
        }
        lines = [
            f"Language      : {preset_name}",
            f"Source File   : {self.var_code_file.get()}",
            f"Output File   : {self.var_out_file.get()}",
            f"Existing File : {conflict_desc}",
            f"Shell         : {shell_names.get(self.var_shell_type.get(), 'System Default')}",
            f"Run Command   : {self.var_run_cmd.get().strip() or '(none — write file only)'}",
            f"Cleanup       : {'Yes' if self.var_cleanup.get() else 'No'}"
            + ("  [DRY-RUN PREVIEW]" if self.var_dry_run.get() else ""),
        ]
        self.txt_summary.config(state="normal")
        self.txt_summary.delete("1.0", "end")
        self.txt_summary.insert("1.0", "\n".join(lines))
        self.txt_summary.config(state="disabled")

    def _page_console(self):
        self.lbl_console_status, self.txt_console = build_console_widget(self.content, self._clear_console)

    def _clear_console(self):
        if hasattr(self, "txt_console"):
            self.txt_console.config(state="normal")
            self.txt_console.delete("1.0", "end")
            self.txt_console.config(state="disabled")

    def _append_console(self, text: str, tag: str | None = None):
        if not hasattr(self, "txt_console"):
            return
        self.txt_console.config(state="normal")
        if tag:
            self.txt_console.insert("end", text, tag)
        else:
            self.txt_console.insert("end", text)
        self.txt_console.see("end")
        self.txt_console.config(state="disabled")