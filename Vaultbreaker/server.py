import logging
import socket
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from rich.console import Console
from rich.panel import Panel
from game_bridge import MultiRoomManager, BASE_DIR

PORT = 8000
console = Console()
manager = MultiRoomManager()

app = Flask(__name__, static_folder=BASE_DIR)
CORS(app)

# Silence noisy per-poll HTTP request logs so the terminal stays clean
logging.getLogger("werkzeug").setLevel(logging.ERROR)

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

@app.route("/")
@app.route("/hostjoin")
@app.route("/playerjoin")
def serve_index():
    return send_from_directory(BASE_DIR, "index.html")

@app.route("/style.css")
def serve_css():
    return send_from_directory(BASE_DIR, "style.css")

@app.route("/ui_effects.js")
def serve_effects_js():
    return send_from_directory(BASE_DIR, "ui_effects.js")

@app.route("/script.js")
def serve_script_js():
    return send_from_directory(BASE_DIR, "script.js")

@app.route("/state", methods=["GET"])
def get_state():
    code = request.args.get("code", "")
    st = manager.get_room_state(code)
    if not st:
        return jsonify({"error": "Room not found"}), 404
    return jsonify(st)

@app.route("/create_host", methods=["POST"])
def create_host():
    body = request.get_json(silent=True) or {}
    res = manager.create_host_room(
        body.get("name", "Host"),
        body.get("max_players", 4),
        body.get("save_json", True),
    )
    return jsonify(res)

@app.route("/join", methods=["POST"])
def join_room():
    body = request.get_json(silent=True) or {}
    res, err = manager.join_room(body.get("code", ""), body.get("name", "Player"))
    if err:
        return jsonify({"error": err}), 400
    return jsonify(res)

@app.route("/start", methods=["POST"])
@app.route("/shop", methods=["POST"])
@app.route("/next_floor", methods=["POST"])
@app.route("/emp", methods=["POST"])
@app.route("/guess", methods=["POST"])
@app.route("/cashout", methods=["POST"])
@app.route("/stop", methods=["POST"])
def handle_game_action():
    body = request.get_json(silent=True) or {}
    code = body.get("code", "")
    manager.action(code, request.path, body)
    return jsonify({"ok": True})

if __name__ == "__main__":
    ip = get_local_ip()
    console.print(Panel(
        f"[bold green]✔ Flask + CORS Server Live on Port {PORT}[/bold green]\n\n"
        f"[bold yellow]Host Join   :[/bold yellow] http://{ip}:{PORT}/hostjoin\n"
        f"[bold cyan]Player Join :[/bold cyan] http://{ip}:{PORT}/playerjoin\n\n"
        f"[dim]Running 24/7 for all rooms. Press Ctrl+C to shut down cleanly.[/dim]",
        title="VAULT BREAKER SERVER",
        border_style="yellow"
    ))

    try:
        app.run(host="0.0.0.0", port=PORT, threaded=True)
    except KeyboardInterrupt:
        console.print("\n[bold red][SHUTDOWN] Ctrl+C pressed — Flask server closed cleanly.[/bold red]")
