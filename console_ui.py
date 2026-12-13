from pathlib import Path
import tkinter as tk
from tkinter import ttk

from keyboard_shortcuts import bind_confirm_delete_shortcuts
from wizard_state import apply_window_icon

class ConfirmDeleteDialog(tk.Toplevel):
    """Single modal checklist dialog to confirm deleting all or selected cleanup items."""

    def __init__(self, parent: tk.Tk, paths: list[Path]):
        super().__init__(parent)
        self.title("Confirm Cleanup Deletion")
        self.geometry("480x400")
        self.minsize(460, 320)
        self.resizable(False, True)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)
        self.protocol("WM_DELETE_WINDOW", self._skip_all)

        self.paths = paths
        self.approved: list[Path] = []
        self.vars: list[tk.BooleanVar] = []

        # 1. Top Header Banner
        header = tk.Frame(self, bg="#1e3a5f", height=48)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)
        tk.Label(
            header,
            text=f"Confirm Cleanup ({len(paths)} item{'s' if len(paths) != 1 else ''})",
            font=("Segoe UI", 11, "bold"),
            bg="#1e3a5f",
            fg="white",
        ).pack(anchor="w", padx=16, pady=12)

        # 2. Pack Bottom Action Buttons FIRST so they never get pushed off-screen
        footer_wrap = tk.Frame(self)
        footer_wrap.pack(fill="x", side="bottom")
        tk.Frame(footer_wrap, height=1, bg="#cbd5e1").pack(fill="x")

        footer = tk.Frame(footer_wrap, pady=10, padx=16)
        footer.pack(fill="x")

        ttk.Button(footer, text="No (Skip All — Esc)", width=18, command=self._skip_all).pack(side="right", padx=(8, 0))
        btn_yes = tk.Button(
            footer,
            text="Yes (Delete — Enter)",
            font=("Segoe UI", 9, "bold"),
            bg="#dc2626",
            fg="white",
            activebackground="#b91c1c",
            activeforeground="white",
            relief="flat",
            padx=14,
            pady=5,
            cursor="hand2",
            command=self._delete_selected,
        )
        btn_yes.pack(side="right")

        # 3. Middle Scrollable Checklist fills remaining space cleanly
        body = tk.Frame(self, bg="white", padx=16, pady=12)
        body.pack(fill="both", expand=True)

        tk.Label(
            body,
            text="Select the generated files or folders you want to delete:",
            font=("Segoe UI", 9),
            bg="white",
            fg="#334155",
        ).pack(anchor="w", pady=(0, 6))

        sel_bar = tk.Frame(body, bg="white")
        sel_bar.pack(fill="x", pady=(0, 6))
        ttk.Button(sel_bar, text="Select All", command=lambda: self._set_all(True)).pack(side="left", padx=(0, 6))
        ttk.Button(sel_bar, text="Deselect All", command=lambda: self._set_all(False)).pack(side="left")

        list_box = tk.Frame(body, bg="white", bd=1, relief="solid")
        list_box.pack(fill="both", expand=True)

        canvas = tk.Canvas(list_box, bg="white", highlightthickness=0)
        sb = ttk.Scrollbar(list_box, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg="white")

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)

        canvas.pack(side="left", fill="both", expand=True, padx=6, pady=4)
        sb.pack(side="right", fill="y")

        for p in paths:
            is_dir = p.is_dir() and not p.is_symlink()
            label = f"{p.name}/  (folder)" if is_dir else p.name
            var = tk.BooleanVar(value=True)
            self.vars.append(var)
            tk.Checkbutton(
                inner,
                text=label,
                variable=var,
                font=("Consolas", 9),
                bg="white",
                activebackground="white",
            ).pack(anchor="w", pady=1)

        bind_confirm_delete_shortcuts(self)
        self.focus_force()

def build_console_widget(parent: tk.Frame, clear_cmd) -> tuple[tk.Label, tk.Text]:
    """Build the embedded dark terminal output widget inside the wizard window."""
    top_bar = tk.Frame(parent, bg="white")
    top_bar.pack(fill="x", pady=(0, 6))

    lbl_status = tk.Label(
        top_bar,
        text="Running...",
        font=("Segoe UI", 10, "bold"),
        fg="#1d4ed8",
        bg="white",
    )
    lbl_status.pack(side="left")

    ttk.Button(top_bar, text="Clear Console", command=clear_cmd).pack(side="right")

    console_frame = tk.Frame(parent, bg="#0f172a", bd=1, relief="solid")
    console_frame.pack(fill="both", expand=True)

    txt_console = tk.Text(
        console_frame,
        font=("Consolas", 9),
        bg="#0f172a",
        fg="#f8fafc",
        insertbackground="white",
        padx=10,
        pady=8,
        wrap="word",
        state="disabled",
        relief="flat",
    )
    sb = ttk.Scrollbar(console_frame, orient="vertical", command=txt_console.yview)
    txt_console.configure(yscrollcommand=sb.set)

    txt_console.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")

    txt_console.tag_config("info", foreground="#38bdf8")
    txt_console.tag_config("success", foreground="#4ade80")
    txt_console.tag_config("error", foreground="#f87171")
    txt_console.tag_config("cmd", foreground="#facc15")

    return lbl_status, txt_console
