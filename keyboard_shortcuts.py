import platform
import tkinter as tk
from tkinter import messagebox

try:
    import keyboard as _global_keyboard  # Optional third-party library (`pip install keyboard`)
    HAS_GLOBAL_KEYBOARD = True
except ImportError:
    _global_keyboard = None
    HAS_GLOBAL_KEYBOARD = False

IS_MAC = platform.system() == "Darwin"
PRIMARY_MOD = "Command" if IS_MAC else "Control"
PRIMARY_LABEL = "Cmd" if IS_MAC else "Ctrl"
ALT_MOD = "Option" if IS_MAC else "Alt"
ALT_LABEL = "Option" if IS_MAC else "Alt"

def _bind_safe(widget: tk.Misc, sequence: str, callback):
    """Bind a Tk event sequence and return 'break' so default widget bindings don't double-fire."""
    def handler(event):
        callback()
        return "break"

    widget.bind(sequence, handler)
    # Also bind uppercase letter if sequence ends with -<lowercase>
    if len(sequence) >= 3 and sequence.endswith(">") and sequence[-2].islower() and sequence[-3] == "-":
        upper_seq = sequence[:-2] + sequence[-2].upper() + ">"
        widget.bind(upper_seq, handler)

def show_shortcuts_help(parent: tk.Misc):
    """Display an OS-specific keyboard shortcut reference dialog."""
    mod = PRIMARY_LABEL
    alt = ALT_LABEL
    help_text = (
        f"Wizard Navigation:\n"
        f"  • Next / Run Now        : {mod}+Enter  or  {alt}+Right\n"
        f"  • Back / Setup          : {alt}+Left  or  {mod}+[\n"
        f"  • Jump to Step 1 / 2 / 3: {mod}+1  /  {mod}+2  /  {mod}+3\n"
        f"  • Cancel / Close        : Esc  or  {mod}+W\n"
        f"  • Shortcut Help         : F1  or  {mod}+/\n\n"
        f"Step 1 (Language):\n"
        f"  • Add New Language      : {mod}+N\n\n"
        f"Step 2 (Files):\n"
        f"  • Browse Source File    : {mod}+O\n"
        f"  • Choose Output File    : {mod}+S\n"
        f"  • Toggle Advanced       : {mod}+E\n"
        f"  • Browse Shared Library : {mod}+L\n\n"
        f"Step 3 (Run & Cleanup):\n"
        f"  • Run Now               : {mod}+R  or  F5\n"
        f"  • Toggle Cleanup        : {mod}+K\n"
        f"  • Toggle Protect Files  : {mod}+P\n"
        f"  • Toggle Dry-Run        : {mod}+D\n"
        f"  • Toggle Advanced       : {mod}+E\n"
        f"  • Save Default Shell    : {mod}+Shift+S\n\n"
        f"Execution Console:\n"
        f"  • Run Again             : {mod}+R  or  F5\n"
        f"  • Clear Console         : {mod}+L  or  {mod}+K\n\n"
        f"Dialogs (Add Language / Confirm Delete):\n"
        f"  • Save / Yes (Delete)   : Enter  or  {mod}+Enter\n"
        f"  • Cancel / No (Skip)    : Esc\n"
        f"  • Select All / Deselect : {mod}+A  /  {mod}+Shift+A"
    )
    messagebox.showinfo(f"Keyboard Shortcuts ({platform.system()})", help_text, parent=parent)

def bind_wizard_shortcuts(wizard) -> None:
    """Bind all cross-platform shortcuts to the main WriteCodeWizard window."""
    # Navigation
    _bind_safe(wizard, f"<{PRIMARY_MOD}-Return>", lambda: wizard._trigger_primary_action())
    _bind_safe(wizard, f"<{ALT_MOD}-Right>", lambda: wizard._trigger_primary_action())
    _bind_safe(wizard, f"<{ALT_MOD}-Left>", lambda: wizard._trigger_back_action())
    _bind_safe(wizard, f"<{PRIMARY_MOD}-bracketleft>", lambda: wizard._trigger_back_action())
    _bind_safe(wizard, "<Escape>", lambda: wizard._cancel())
    _bind_safe(wizard, f"<{PRIMARY_MOD}-w>", lambda: wizard._cancel())

    # Help
    _bind_safe(wizard, "<F1>", lambda: show_shortcuts_help(wizard))
    _bind_safe(wizard, f"<{PRIMARY_MOD}-slash>", lambda: show_shortcuts_help(wizard))

    # Jump directly to steps 1, 2, 3 (when not running)
    _bind_safe(wizard, f"<{PRIMARY_MOD}-Key-1>", lambda: wizard._jump_to_step(0))
    _bind_safe(wizard, f"<{PRIMARY_MOD}-Key-2>", lambda: wizard._jump_to_step(1))
    _bind_safe(wizard, f"<{PRIMARY_MOD}-Key-3>", lambda: wizard._jump_to_step(2))

    # Step 1: Add New Preset
    _bind_safe(wizard, f"<{PRIMARY_MOD}-n>", lambda: wizard._open_new_preset() if wizard.current_step == 0 else None)

    # Step 2: File Pickers & Library
    _bind_safe(wizard, f"<{PRIMARY_MOD}-o>", lambda: wizard._browse_source() if wizard.current_step == 1 else None)
    _bind_safe(wizard, f"<{PRIMARY_MOD}-s>", lambda: wizard._browse_output() if wizard.current_step == 1 else None)
    _bind_safe(
        wizard,
        f"<{PRIMARY_MOD}-l>",
        lambda: wizard._browse_lib() if wizard.current_step == 1 else (wizard._clear_console() if wizard.in_console else None),
    )

    # Step 2 & Step 3: Toggle Advanced Features
    _bind_safe(wizard, f"<{PRIMARY_MOD}-e>", lambda: wizard._toggle_current_advanced())

    # Step 3 & Console: Run / Run Again
    _bind_safe(wizard, f"<{PRIMARY_MOD}-r>", lambda: wizard._trigger_run_shortcut())
    _bind_safe(wizard, "<F5>", lambda: wizard._trigger_run_shortcut())

    # Step 3: Cleanup / Protect / Dry-Run / Save Shell toggles
    _bind_safe(wizard, f"<{PRIMARY_MOD}-k>", lambda: wizard._toggle_cleanup_or_clear())
    _bind_safe(wizard, f"<{PRIMARY_MOD}-p>", lambda: wizard._toggle_protect_existing())
    _bind_safe(wizard, f"<{PRIMARY_MOD}-d>", lambda: wizard._toggle_dry_run())
    _bind_safe(
        wizard,
        f"<{PRIMARY_MOD}-Shift-S>",
        lambda: wizard._save_default_shell() if (wizard.current_step == 2 and not wizard.in_console) else None,
    )

    # Optional third-party global hotkey to focus the wizard window (`pip install keyboard`)
    if HAS_GLOBAL_KEYBOARD:
        try:
            _global_keyboard.add_hotkey("ctrl+alt+w", lambda: wizard.after(0, wizard.lift))
        except Exception:
            pass

def bind_preset_dialog_shortcuts(dialog) -> None:
    """Bind cross-platform shortcuts to NewPresetDialog."""
    _bind_safe(dialog, "<Return>", dialog._save)
    _bind_safe(dialog, f"<{PRIMARY_MOD}-Return>", dialog._save)
    _bind_safe(dialog, f"<{PRIMARY_MOD}-s>", dialog._save)
    _bind_safe(dialog, "<Escape>", dialog.destroy)
    _bind_safe(dialog, f"<{PRIMARY_MOD}-w>", dialog.destroy)

def bind_confirm_delete_shortcuts(dialog) -> None:
    """Bind cross-platform shortcuts to ConfirmDeleteDialog."""
    _bind_safe(dialog, "<Return>", dialog._delete_selected)
    _bind_safe(dialog, f"<{PRIMARY_MOD}-Return>", dialog._delete_selected)
    _bind_safe(dialog, "<Escape>", dialog._skip_all)
    _bind_safe(dialog, f"<{PRIMARY_MOD}-w>", dialog._skip_all)
    _bind_safe(dialog, f"<{PRIMARY_MOD}-a>", lambda: dialog._set_all(True))
    _bind_safe(dialog, f"<{PRIMARY_MOD}-Shift-A>", lambda: dialog._set_all(False))
