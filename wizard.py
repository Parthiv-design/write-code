import argparse
import tkinter as tk
from tkinter import ttk

from keyboard_shortcuts import PRIMARY_LABEL, bind_wizard_shortcuts, show_shortcuts_help
from runconsole import ConsoleRunner
from wizard_pages import WizardPagesMixin
from wizard_state import apply_window_icon

class WriteCodeWizard(WizardPagesMixin, tk.Tk):
    """Clean 3-step Setup Wizard with Back / Next / Run Now, ConsoleRunner, and full shortcuts."""

    def __init__(self, args: argparse.Namespace, config: dict, presets: dict, token_splitter, dir_lister):
        
        super().__init__()
        self.title("writecode.py Setup Wizard")
        self.geometry("620x460")
        self.resizable(False, False)
        apply_window_icon(self)

        self.args = args
        self.config_data = config
        self.presets = presets
        self.split_cli_tokens = token_splitter
        self.get_existing_dir_items = dir_lister
        self.submitted = False
        self.is_running = False
        self.in_console = False
        self.files_adv_visible = False
        self.adv_features_visible = False

        self._init_wizard_vars(args, config, presets)

        # Top Header Banner
        header = tk.Frame(self, bg="#1e3a5f", height=62)
        header.pack(fill="x")
        header.pack_propagate(False)

        header_top = tk.Frame(header, bg="#1e3a5f")
        header_top.pack(fill="x", padx=20, pady=(9, 0))

        self.lbl_title = tk.Label(
            header_top, text="", font=("Segoe UI", 13, "bold"), bg="#1e3a5f", fg="white"
        )
        self.lbl_title.pack(side="left")

        tk.Button(
            header_top,
            text=f"Shortcuts (F1 / {PRIMARY_LABEL}+/)",
            font=("Segoe UI", 8),
            bg="#2b4c7e",
            fg="white",
            activebackground="#3b639e",
            activeforeground="white",
            relief="flat",
            padx=8,
            pady=2,
            cursor="hand2",
            command=lambda: show_shortcuts_help(self),
        ).pack(side="right")

        self.lbl_subtitle = tk.Label(
            header, text="", font=("Segoe UI", 9), bg="#1e3a5f", fg="#cbd5e1"
        )
        self.lbl_subtitle.pack(anchor="w", padx=20)

        # Page Container
        self.content = tk.Frame(self, bg="white", padx=22, pady=14)
        self.content.pack(fill="both", expand=True)

        # Bottom Navigation Bar (< Back | Next > | Cancel)
        tk.Frame(self, height=1, bg="#cbd5e1").pack(fill="x")
        nav = tk.Frame(self, pady=10, padx=20)
        nav.pack(fill="x", side="bottom")

        self.lbl_step = tk.Label(nav, text="", font=("Segoe UI", 9), fg="#475569")
        self.lbl_step.pack(side="left")

        self.btn_cancel = ttk.Button(nav, text="Cancel", width=11, command=self._cancel)
        self.btn_cancel.pack(side="right", padx=(6, 0))

        self.btn_next = ttk.Button(nav, text="Next >", width=12, command=self._next_step)
        self.btn_next.pack(side="right", padx=6)

        self.btn_back = ttk.Button(nav, text="< Back", width=11, command=self._prev_step)
        self.btn_back.pack(side="right")

        self.steps = [
            ("Step 1 of 3 — Language", "Pick your programming language to auto-fill defaults.", self._page_language),
            ("Step 2 of 3 — Your Files", "Choose your input code file and target output filename.", self._page_files),
            ("Step 3 of 3 — Run & Finish", "Confirm your run command, cleanup options, and start.", self._page_run_and_review),
        ]
        self.current_step = 0
        self._show_step(0)

        bind_wizard_shortcuts(self)

    def _clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    def _show_step(self, index: int):
        self._clear_content()
        self.in_console = False
        self.current_step = index
        title, subtitle, builder = self.steps[index]
        self.lbl_title.config(text=title)
        self.lbl_subtitle.config(text=subtitle)
        self.lbl_step.config(text=f"Step {index + 1} of {len(self.steps)}")

        self.files_adv_visible = False
        self.adv_features_visible = False
        self.geometry("620x460")

        builder()

        self.btn_back.config(text="< Back", state="normal" if index > 0 else "disabled", command=self._prev_step)
        self.btn_cancel.config(text="Cancel", state="normal")
        if index == len(self.steps) - 1:
            self.btn_next.config(text="Run Now", state="normal", command=self._start_execution)
        else:
            self.btn_next.config(text="Next >", state="normal", command=self._next_step)

    def _next_step(self):
        if not self._validate_and_commit_step():
            return
        if self.current_step < len(self.steps) - 1:
            self._show_step(self.current_step + 1)

    def _prev_step(self):
        if self.current_step == 2:
            self._sync_skip_checkboxes()
        if self.current_step > 0:
            self._show_step(self.current_step - 1)

    def _cancel(self):
        if self.is_running:
            return
        self.submitted = False
        self.destroy()

    # --- KEYBOARD SHORTCUT DISPATCHERS ---

    def _trigger_primary_action(self):
        if self.is_running:
            return
        if self.in_console:
            self._start_execution()
        elif self.current_step == len(self.steps) - 1:
            self._start_execution()
        else:
            self._next_step()

    def _trigger_back_action(self):
        if self.is_running:
            return
        if self.in_console:
            self._show_step(2)
        elif self.current_step > 0:
            self._prev_step()

    def _jump_to_step(self, target_index: int):
        if self.is_running or self.in_console:
            return
        if target_index == self.current_step:
            return
        if target_index > self.current_step:
            while self.current_step < target_index:
                if not self._validate_and_commit_step():
                    return
                self._show_step(self.current_step + 1)
        else:
            self._show_step(target_index)

    def _toggle_current_advanced(self):
        if self.is_running or self.in_console:
            return
        if self.current_step == 1 and hasattr(self, "_toggle_files_advanced"):
            self._toggle_files_advanced()
        elif self.current_step == 2 and hasattr(self, "_toggle_advanced_features"):
            self._toggle_advanced_features()

    def _trigger_run_shortcut(self):
        if self.is_running:
            return
        if self.in_console or self.current_step == len(self.steps) - 1:
            self._start_execution()

    def _toggle_cleanup_or_clear(self):
        if self.is_running:
            return
        if self.in_console:
            self._clear_console()
        elif self.current_step == 2:
            self.var_cleanup.set(not self.var_cleanup.get())
            self._refresh_summary_box()

    def _toggle_protect_existing(self):
        if self.is_running or self.in_console or self.current_step != 2:
            return
        self.var_protect_existing.set(not self.var_protect_existing.get())
        self._refresh_summary_box()

    def _toggle_dry_run(self):
        if self.is_running or self.in_console or self.current_step != 2:
            return
        self.var_dry_run.set(not self.var_dry_run.get())
        self._refresh_summary_box()

    # --- EXECUTION ---

    def _start_execution(self):
        self._commit_args()
        self.files_adv_visible = False
        self.adv_features_visible = False
        self.in_console = True
        self.geometry("660x500")

        self._clear_content()
        self.lbl_title.config(text="Execution Console")
        self.lbl_subtitle.config(text="Live output from writing, running, and cleaning up your code.")
        self.lbl_step.config(text="Console")

        self._page_console()

        self.is_running = True
        self.btn_back.config(state="disabled")
        self.btn_next.config(text="Running...", state="disabled")
        self.btn_cancel.config(text="Close", state="disabled")

        runner = ConsoleRunner(
            parent=self,
            args=self.args,
            conflict_mode=self.var_conflict_mode.get(),
            shell_type=self.var_shell_type.get(),
            append_cb=self._append_console,
            status_cb=lambda text, color: self.lbl_console_status.config(text=text, fg=color),
            done_cb=self._on_execution_finished,
        )
        runner.start()

    def _on_execution_finished(self, success: bool):
        self.is_running = False
        if success:
            self.lbl_console_status.config(text="Completed Successfully", fg="#16a34a")
        else:
            self.lbl_console_status.config(text="Finished with Errors", fg="#dc2626")

        self.btn_back.config(text="< Back to Setup", state="normal", command=lambda: self._show_step(2))
        self.btn_next.config(text="Run Again", state="normal", command=self._start_execution)
        self.btn_cancel.config(text="Close", state="normal", command=self._cancel)
