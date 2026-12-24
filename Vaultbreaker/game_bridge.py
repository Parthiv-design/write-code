import json
import os
import sqlite3
import time
from c_bindings import (
    BASE_DIR,
    check_room_timeout,
    create_new_room_dict,
    execute_emp_scan,
    finalize_and_export_room,
    generate_code,
    process_shop_purchase,
    resolve_box_guess,
    setup_floor_in_c,
)

DB_PATH = os.path.join(BASE_DIR, "rooms.db")

class MultiRoomManager:
    def __init__(self):
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS rooms (
                    code TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    last_active REAL NOT NULL
                )
            """)

    def _connect(self):
        conn = sqlite3.connect(DB_PATH, timeout=10.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _cleanup_old_rooms(self, conn):
        cutoff = time.time() - 3600
        conn.execute("DELETE FROM rooms WHERE last_active < ?", (cutoff,))

    def _load_room(self, conn, code):
        row = conn.execute("SELECT data FROM rooms WHERE code = ?", (code.upper(),)).fetchone()
        return json.loads(row[0]) if row else None

    def _save_room(self, conn, room):
        conn.execute(
            "INSERT OR REPLACE INTO rooms (code, data, last_active) VALUES (?, ?, ?)",
            (room["code"], json.dumps(room), room["last_active"]),
        )

    def create_host_room(self, host_name, max_players=0, save_json=True):
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            self._cleanup_old_rooms(conn)
            code = generate_code()
            room = create_new_room_dict(code, host_name, max_players, save_json)
            self._save_room(conn, room)
            conn.commit()
            return {"code": code, "player_idx": 0, "is_host": True}

    def join_room(self, code, name):
        clean_code = "".join(ch for ch in code.upper() if ch.isalnum())
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            room = self._load_room(conn, clean_code)
            if not room:
                return None, "Room not found! Check the 7-letter code from your Host."
            if room["started"]:
                return None, "That game already started!"
            if room["max_players"] > 0 and len(room["players"]) >= room["max_players"]:
                return None, "That room is already full!"

            clean_name = name.strip()[:16] or "Player"
            room["players"].append({
                "name": clean_name, "score": 0, "attempts": 6,
                "shields": 0, "emps": 0, "alive": True
            })
            room["last_active"] = time.time()
            cap_txt = "∞" if room["max_players"] == 0 else str(room["max_players"])
            room["log"].insert(0, f"🎉 {clean_name} joined ({len(room['players'])}/{cap_txt})!")
            self._save_room(conn, room)
            conn.commit()
            return {"code": clean_code, "player_idx": len(room["players"]) - 1, "is_host": False}, None

    def get_room_state(self, code):
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            room = self._load_room(conn, code)
            if not room:
                return None
            check_room_timeout(room)
            self._save_room(conn, room)
            conn.commit()

            pub = {k: v for k, v in room.items() if k not in ("actual", "treasure")}
            pub["time_left"] = max(0, round(room["turn_deadline"] - time.time(), 1))
            return pub

    def action(self, code, path, body):
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            room = self._load_room(conn, code)
            if not room:
                return
            room["last_active"] = time.time()
            p_idx = body.get("player_idx")

            if path == "/start" and p_idx == 0 and not room["started"]:
                room["started"] = True
                setup_floor_in_c(room)
                room["log"].insert(0, f"🚀 Floor 1 started ({len(room['display'])} vaults)! {room['players'][0]['name']}'s turn!")

            elif path == "/shop" and room["shop_open"] and p_idx is not None:
                process_shop_purchase(room, p_idx, body.get("item"))

            elif path == "/next_floor" and p_idx == 0 and room["shop_open"]:
                room["shop_open"] = False
                room["floor"] += 1
                setup_floor_in_c(room)
                room["log"].insert(0, f"⬇️ Went down to Floor {room['floor']} ({len(room['display'])} vaults)!")

            elif path == "/emp" and room["started"] and not room["shop_open"] and p_idx == room["turn_idx"]:
                execute_emp_scan(room, p_idx)

            elif path == "/guess" and room["started"] and not room["shop_open"] and not room["ended"] and p_idx == room["turn_idx"]:
                resolve_box_guess(room, p_idx, body.get("box"))

            elif path == "/cashout" and p_idx == 0 and room["started"]:
                finalize_and_export_room(room, f"Host {room['players'][0]['name']} cashed out with the gold!")

            elif path == "/stop" and p_idx == 0 and room["started"]:
                finalize_and_export_room(room, f"Host {room['players'][0]['name']} stopped the game!")

            self._save_room(conn, room)
            conn.commit()
