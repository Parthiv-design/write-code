import os
import platform
import shutil
import subprocess
import sys
import time
from rich.console import Console
from rich.panel import Panel
from rich.progress import track
from rich.table import Table

console = Console()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

def get_build_command():
    system = platform.system()
    if system == "Windows":
        return system, "vault_engine.dll", ["gcc", "-shared", "-o", "vault_engine.dll", "vault_engine.c", "board.c", "score.c"]
    elif system == "Darwin":
        return system, "vault_engine.dylib", ["gcc", "-shared", "-fPIC", "-o", "vault_engine.dylib", "vault_engine.c", "board.c", "score.c"]
    else:
        return system, "vault_engine.so", ["gcc", "-shared", "-fPIC", "-o", "vault_engine.so", "vault_engine.c", "board.c", "score.c"]

def verify_source_files():
    required = ["vault.h", "board.c", "score.c", "vault_engine.c", "c_bindings.py", "game_bridge.py", "server.py", "index.html", "style.css", "ui_effects.js", "script.js"]
    missing = [f for f in required if not os.path.exists(f)]
    if missing:
        console.print(Panel(f"[bold red]Missing required files:[/bold red] {', '.join(missing)}", border_style="red"))
        sys.exit(1)

def compile_c_engine(lib_name, cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        console.print(Panel(
            f"[bold red]GCC Compilation Failed![/bold red]\n\n{result.stderr}",
            title="Build Error",
            border_style="red"
        ))
        sys.exit(1)

def launch_server():
    uv_path = shutil.which("uv")
    if uv_path:
        proc = subprocess.run([uv_path, "run", "--system", "server.py"])
        if proc.returncode == 0:
            return 0
        console.print("[bold yellow]⚠ 'uv run --system' exited with an error — falling back to standard Python...[/bold yellow]")
    return subprocess.run([sys.executable, "server.py"]).returncode

def main():
    console.print(Panel.fit(
        "[bold yellow]VAULT BREAKER — 24/7 BUILD & LAUNCH PIPELINE[/bold yellow]",
        border_style="bright_blue"
    ))

    system, lib_name, cmd = get_build_command()
    runner_label = "uv run --system (fallback: python)" if shutil.which("uv") else "python (standard)"

    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Component", style="bold white")
    table.add_column("Configuration", style="green")
    table.add_row("Target OS", f"{system} -> {lib_name}")
    table.add_row("C Engine", "vault_engine.c + board.c + score.c")
    table.add_row("Python Runner", runner_label)
    table.add_row("Web Server", "Flask + Flask-CORS (Port 8000)")
    console.print(table)
    console.print()

    build_steps = [
        ("Verifying project files", verify_source_files),
        (f"Compiling {lib_name} with GCC", lambda: compile_c_engine(lib_name, cmd)),
        ("Preparing 24/7 Flask server", lambda: time.sleep(0.3)),
    ]

    for step_name, action in track(build_steps, description="[bold cyan]Building Vault Breaker...[/bold cyan]"):
        action()

    console.print(f"\n[bold green]✔ Build Complete![/bold green] Starting 24/7 server watchdog (Press [bold]Ctrl+C[/bold] to stop)...\n")

    try:
        while True:
            code = launch_server()
            if code == 0:
                break
            console.print("[bold yellow]⚠ Server exited unexpectedly — restarting in 2 seconds...[/bold yellow]")
            time.sleep(2)
    except KeyboardInterrupt:
        console.print("\n[bold red]✖ Shutdown signal received. Vault Breaker stopped cleanly.[/bold red]")

if __name__ == "__main__":
    main()
