# writecode.py

A cross-platform Python utility and graphical **Setup Wizard** that reads source code from a file, writes it to disk through a C shared library (`ctypes`), executes a configurable build/run command in your chosen shell, and cleans up newly generated build artifacts safely.

---

## Features

- **3-Step GUI Setup Wizard (`tkinter`):** Beginner-friendly interface with `< Back` / `Next >` / `Run Now` navigation, native file pickers, language presets, and collapsible **Advanced Features** panels.
- **Embedded Live Execution Console:** Streams stdout/stderr from compilers and scripts in real time inside the wizard window without freezing.
- **Smart File-Conflict Protection:** Choose to overwrite existing output files or automatically generate numbered copies (`main_1.c`, `main_2.c`) without modifying the original.
- **Snapshot-Based Cleanup (`snapshot_files.py`):** Captures a pre-run directory snapshot so cleanup only removes newly generated files—leaving pre-existing project files untouched—with a single batch confirmation checklist (`Yes (Delete)` / `No (Skip All)`).
- **Multi-Shell Execution:** Run commands using the system default shell, **Command Prompt (`cmd.exe`)**, **Windows PowerShell (`powershell.exe`)**, or **PowerShell 7 (`pwsh`)**, and persist your preferred default shell in `presets.json`.
- **Full CLI & Terminal Fallback Parity:** Every GUI option has a matching CLI flag, and headless systems without `tkinter` automatically fall back to interactive terminal prompts.
- **Zero Required Third-Party Dependencies:** Runs 100% on Python 3.10+ standard library modules.

---

## Requirements & Setup

### Python Version
- **Python 3.10 or newer**

### Dependencies
No `pip` packages are required. Everything (including `tkinter`) uses Python's built-in standard library.

- **Windows & macOS:** `tkinter` is included automatically with standard [Python.org](https://python.org) installers.
- **Linux (if `tkinter` is not pre-installed):**
  ```bash
  # Debian / Ubuntu
  sudo apt install python3-tk

  # Fedora / RHEL
  sudo dnf install python3-tkinter

  # Arch Linux
  sudo pacman -S tk
  ```

*(Optional)* If you want the global background hotkey (`Ctrl+Alt+W`) to focus the wizard window from anywhere, uncomment `keyboard>=0.13.5` in `requirements.txt` and run:
```bash
pip install -r requirements.txt
```

---

## Quick Start

### 1. Launch the GUI Setup Wizard
Running `writecode.py` with no arguments (or with `--menu`) opens the 3-step Setup Wizard:
```bash
python writecode.py
```

### 2. Run Directly via CLI
```bash
# Use a language preset from presets.json
python writecode.py -p python -c input_code.txt -f app.py

# Compile and run C code in PowerShell, then clean up only newly generated files
python writecode.py -p c -c snippet.txt -f main.c --shell powershell --cleanup --protect-existing

# Create a separate numbered output file if main.c already exists
python writecode.py -p c -c snippet.txt -f main.c --conflict-mode separate

# Preview all actions without modifying disk (Dry Run)
python writecode.py -p rust -c snippet.txt -f main.rs --cleanup --dry-run
```

---

## CLI Flags Reference

| Flag | Description |
| :--- | :--- |
| `--menu` | Launch the interactive GUI Setup Wizard (default when no flags are passed). |
| `-p`, `--preset <key>` | Auto-fill filename, run command, shell, and cleanup globs from `presets.json`. |
| `-c`, `--code-file <path>` | Path to the source file containing the code to read. |
| `-f`, `--file <path>` | Target output filename **with extension** (e.g., `main.c`, `script.py`). |
| `--conflict-mode {overwrite,separate}` | Choose whether to overwrite an existing output file or create `stem_1.ext`. |
| `-l`, `--lib <name_or_path>` | C shared library name without extension or full path (defaults to `FileOpen`). |
| `--run-command "<cmd>"` | Shell command to run after writing (`{file}` and `{stem}` placeholders supported). |
| `--shell {default,cmd,powershell,pwsh}` | Terminal used to execute `--run-command`. |
| `--save-default-shell` | Save the `--shell` choice as `default_shell` in `presets.json`. |
| `--cleanup` | Delete the generated file and compiled artifacts after execution. |
| `--cleanup-extra <globs...>` | Additional files, folders, or globs to delete (e.g., `{stem}.o`, `**/__pycache__`). |
| `--protect-existing` | Snapshot the target directory beforehand so cleanup only removes newly generated files. |
| `--skip-files <globs...>` | Specific files, folders, or globs to exclude from cleanup. |
| `-y`, `--yes` | Auto-confirm all cleanup deletions without prompting. |
| `--dry-run` | Preview all file writes, commands, and cleanup targets without modifying disk. |

---

## Keyboard Shortcuts

Press **`F1`** or **`Ctrl+/`** (**`Cmd+/`** on macOS) inside the wizard at any time to open the shortcut cheat sheet.

| Action | Windows / Linux | macOS |
| :--- | :--- | :--- |
| Next Step / Run Now / Run Again | `Ctrl+Enter` or `Alt+Right` | `Cmd+Enter` or `Option+Right` |
| Previous Step / Back to Setup | `Alt+Left` or `Ctrl+[` | `Option+Left` or `Cmd+[` |
| Jump to Step 1 / 2 / 3 | `Ctrl+1` / `Ctrl+2` / `Ctrl+3` | `Cmd+1` / `Cmd+2` / `Cmd+3` |
| Add New Language Preset (Step 1) | `Ctrl+N` | `Cmd+N` |
| Browse Source File (Step 2) | `Ctrl+O` | `Cmd+O` |
| Choose Output File (Step 2) | `Ctrl+S` | `Cmd+S` |
| Browse Shared Library (Step 2) | `Ctrl+L` | `Cmd+L` |
| Toggle Advanced Features (Steps 2 & 3) | `Ctrl+E` | `Cmd+E` |
| Run Now / Run Again (Step 3 & Console) | `Ctrl+R` or `F5` | `Cmd+R` or `F5` |
| Toggle Cleanup (Step 3) / Clear Console | `Ctrl+K` | `Cmd+K` |
| Toggle Protect Existing Files (Step 3) | `Ctrl+P` | `Cmd+P` |
| Toggle Dry-Run Preview (Step 3) | `Ctrl+D` | `Cmd+D` |
| Save Default Shell (Step 3) | `Ctrl+Shift+S` | `Cmd+Shift+S` |
| Confirm Modal / Delete Selected | `Enter` | `Enter` |
| Cancel / Skip All / Close Window | `Esc` or `Ctrl+W` | `Esc` or `Cmd+W` |
| Select All / Deselect All (Cleanup Dialog) | `Ctrl+A` / `Ctrl+Shift+A` | `Cmd+A` / `Cmd+Shift+A` |

---

## Project Structure

```text
├── writecode.py            # Main entry point (loads C shared library, writes code, runs command)
├── cli_flags.py            # CLI flag definitions and choices
├── cli_parser.py           # Argument parsing, preset loading, and shell command builder
├── config.py               # presets.json management and cross-platform shared library finder
├── menu.py                 # Wizard launcher and headless terminal fallback UI
├── wizard.py               # Main 3-step Setup Wizard window controller
├── wizard_state.py         # Wizard Tk state, validation, argument mapping, and Add Language modal
├── wizard_shared.py        # Step 1 (Language) & Step 2 (Files + Conflict Mode) UI builders
├── wizard_pages.py         # Step 3 (Run, Cleanup, Shell Selector & Summary) UI builder
├── runconsole.py           # Background execution worker with live stdout/stderr streaming
├── console_ui.py           # Embedded dark terminal widget and batch Confirm Delete checklist
├── snapshot_files.py       # Pre-run/post-run directory snapshot and diff tracker
├── cleanup.py              # Safe file/directory cleanup with glob matching and batch confirmation
├── keyboard_shortcuts.py   # Cross-platform keyboard shortcut bindings and F1 help dialog
├── presets.json            # Auto-generated user presets, cached library path, and default shell
└── requirements.txt        # Dependency notes (standard library only)
```
