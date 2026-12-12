import tkinter as tk
from tkinter import filedialog, ttk

from wizard_state import NewPresetDialog, WizardStateMixin


class WizardCoreMixin(WizardStateMixin):
    """Step 1 (Language) & Step 2 (Files + File-Conflict Advanced Features) UI builders."""

    # --- STEP 1: LANGUAGE ---

    def _page_language(self):
        tk.Label(
            self.content,
            text="Which programming language are you using?",
            font=("Segoe UI", 11, "bold"),
            bg="white",
            fg="#0f172a",
        ).pack(anchor="w", pady=(4, 4))

        tk.Label(
            self.content,
            text="Choose a language below and we will automatically set up the output filename and run command for you.",
            font=("Segoe UI", 9),
            fg="#475569",
            bg="white",
            wraplength=540,
            justify="left",
        ).pack(anchor="w", pady=(0, 14))

        row = tk.Frame(self.content, bg="white")
        row.pack(fill="x", pady=(0, 12))

        self.preset_display_map: dict[str, str] = {}
        display_choices: list[str] = []
        selected_display = "Custom (I will configure everything manually)"

        for key, meta in self.presets.items():
            label = f"{meta.get('label', key)}  —  ({key})"
            self.preset_display_map[label] = key
            display_choices.append(label)
            if key == self.var_preset.get():
                selected_display = label

        custom_label = "Custom (I will configure everything manually)"
        self.preset_display_map[custom_label] = "__custom__"
        display_choices.append(custom_label)

        self.var_preset_display = tk.StringVar(value=selected_display)
        cmb = ttk.Combobox(
            row,
            textvariable=self.var_preset_display,
            values=display_choices,
            state="readonly",
            font=("Segoe UI", 10),
        )
        cmb.pack(side="left", fill="x", expand=True, padx=(0, 8))
        cmb.bind("<<ComboboxSelected>>", self._on_preset_selected)

        ttk.Button(row, text="+ Add Language...", command=self._open_new_preset).pack(side="right")

        self.lbl_preset_preview = tk.Label(
            self.content,
            text="",
            font=("Segoe UI", 9),
            bg="#f8fafc",
            fg="#334155",
            justify="left",
            padx=14,
            pady=12,
            bd=1,
            relief="solid",
        )
        self.lbl_preset_preview.pack(fill="x", pady=(6, 0))
        self._update_preset_preview()

    def _on_preset_selected(self, _event=None):
        chosen_label = self.var_preset_display.get()
        key = self.preset_display_map.get(chosen_label, "__custom__")
        self.var_preset.set(key)
        self._update_preset_preview()

    def _update_preset_preview(self):
        key = self.var_preset.get()
        if key != "__custom__" and key in self.presets:
            p = self.presets[key]
            preview = (
                f"Preset Details:\n"
                f"  • Suggested Output File : {p.get('default_file', '(none)')}\n"
                f"  • Run Command           : {p.get('run_command', '(none)')}\n"
                f"  • Auto-Cleanup          : {'Enabled' if p.get('cleanup_extra') else 'Optional'}"
            )
        else:
            preview = (
                "Custom Mode:\n"
                "  • You will type your own output filename and shell command in the next steps."
            )
        self.lbl_preset_preview.config(text=preview)

    def _open_new_preset(self):
        dlg = NewPresetDialog(self, self.config_data, self.presets, self.split_cli_tokens)
        self.wait_window(dlg)
        if dlg.created_key:
            self.var_preset.set(dlg.created_key)
            self._show_step(0)

    # --- STEP 2: FILES & FILE-CONFLICT ADVANCED FEATURES ---

    def _page_files(self):
        tk.Label(
            self.content,
            text="Select your source code and where to save it",
            font=("Segoe UI", 11, "bold"),
            bg="white",
            fg="#0f172a",
        ).pack(anchor="w", pady=(4, 12))

        tk.Label(
            self.content,
            text="1. Source Code File (the existing file containing the code to read):",
            font=("Segoe UI", 9, "bold"),
            bg="white",
        ).pack(anchor="w")
        r_src = tk.Frame(self.content, bg="white")
        r_src.pack(fill="x", pady=(3, 12))
        ttk.Entry(r_src, textvariable=self.var_code_file, font=("Segoe UI", 9)).pack(
            side="left", fill="x", expand=True, padx=(0, 8)
        )
        ttk.Button(r_src, text="Browse...", command=self._browse_source).pack(side="right")

        tk.Label(
            self.content,
            text="2. Output Filename (must include extension, e.g., main.c or script.py):",
            font=("Segoe UI", 9, "bold"),
            bg="white",
        ).pack(anchor="w")
        r_out = tk.Frame(self.content, bg="white")
        r_out.pack(fill="x", pady=(3, 10))
        ttk.Entry(r_out, textvariable=self.var_out_file, font=("Segoe UI", 9)).pack(
            side="left", fill="x", expand=True, padx=(0, 8)
        )
        ttk.Button(r_out, text="Save As...", command=self._browse_output).pack(side="right")

        adv_bar = tk.Frame(self.content, bg="white")
        adv_bar.pack(fill="x", pady=(2, 0))
        self.btn_files_adv = ttk.Button(
            adv_bar,
            text="Advanced Features ▾",
            command=self._toggle_files_advanced,
        )
        self.btn_files_adv.pack(anchor="w")

        self.files_adv_panel = tk.Frame(self.content, bg="#f8fafc", bd=1, relief="solid", padx=12, pady=8)

        tk.Label(
            self.files_adv_panel,
            text="If the output file already exists:",
            font=("Segoe UI", 9, "bold"),
            bg="#f8fafc",
            fg="#0f172a",
        ).pack(anchor="w", pady=(0, 2))

        tk.Radiobutton(
            self.files_adv_panel,
            text="Modify / overwrite the existing file",
            variable=self.var_conflict_mode,
            value="overwrite",
            font=("Segoe UI", 8),
            bg="#f8fafc",
            activebackground="#f8fafc",
        ).pack(anchor="w")

        tk.Radiobutton(
            self.files_adv_panel,
            text="Create a separate numbered file (e.g., main_1.c) without modifying the original",
            variable=self.var_conflict_mode,
            value="separate",
            font=("Segoe UI", 8),
            bg="#f8fafc",
            activebackground="#f8fafc",
        ).pack(anchor="w", pady=(0, 6))

        tk.Label(
            self.files_adv_panel,
            text="C Shared Library Name or Path (defaults to 'FileOpen'):",
            font=("Segoe UI", 8, "bold"),
            bg="#f8fafc",
        ).pack(anchor="w")
        r_lib = tk.Frame(self.files_adv_panel, bg="#f8fafc")
        r_lib.pack(fill="x", pady=(2, 0))
        ttk.Entry(r_lib, textvariable=self.var_lib, font=("Segoe UI", 8)).pack(
            side="left", fill="x", expand=True, padx=(0, 6)
        )
        ttk.Button(r_lib, text="Browse...", command=self._browse_lib).pack(side="right")

        if self.files_adv_visible:
            self.files_adv_panel.pack(fill="x", pady=(6, 0))
            self.btn_files_adv.config(text="Advanced Features ▴")
            self.geometry("620x575")

    def _toggle_files_advanced(self):
        if self.files_adv_visible:
            self.files_adv_panel.pack_forget()
            self.btn_files_adv.config(text="Advanced Features ▾")
            self.geometry("620x460")
            self.files_adv_visible = False
        else:
            self.files_adv_panel.pack(fill="x", pady=(6, 0))
            self.btn_files_adv.config(text="Advanced Features ▴")
            self.geometry("620x575")
            self.files_adv_visible = True

    def _browse_source(self):
        path = filedialog.askopenfilename(title="Select Your Source Code File")
        if path:
            self.var_code_file.set(path)

    def _browse_output(self):
        path = filedialog.asksaveasfilename(title="Choose Output Filename")
        if path:
            self.var_out_file.set(path)

    def _browse_lib(self):
        path = filedialog.askopenfilename(
            title="Select Shared Library",
            filetypes=[("Shared Libraries", "*.dll *.so *.dylib"), ("All Files", "*.*")],
        )
        if path:
            self.var_lib.set(path)
