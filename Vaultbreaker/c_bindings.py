import ctypes
import json
import os
import platform
import random
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TURN_LIMIT = 10

system = platform.system()
if system == "Windows":
    lib_name = "vault_engine.dll"
elif system == "Darwin":
    lib_name = "vault_engine.dylib"
else:
    lib_name = "vault_engine.so"

lib_path = os.path.join(BASE_DIR, lib_name)
if not os.path.exists(lib_path):
    raise FileNotFoundError(f"Missing {lib_name}! Run python build.py first.")

c_engine = ctypes.CDLL(lib_path)

c_engine.web_generate_game_code.argtypes = [ctypes.c_char_p]
c_engine.web_setup_board.argtypes = [ctypes.c_int]
c_engine.web_get_box_content.argtypes = [ctypes.c_int]
c_engine.web_get_box_content.restype = ctypes.c_int
c_engine.web_count_adj_traps.argtypes = [ctypes.c_int]
c_engine.web_count_adj_traps.restype = ctypes.c_int
c_engine.web_record_highscore.argtypes = [ctypes.c_int, ctypes.c_int]
c_engine.web_record_highscore.restype = ctypes.c_int

def generate_code():
    buf = ctypes.create_string_buffer(8)
    c_engine.web_generate_game_code(buf)
    return buf.value.decode("ascii")

def get_dynamic_board_size(player_count):
    if player_count <= 4:
        return 20
    if player_count <= 8:
        return 30
    return 40

def get_starting_hearts(num_boxes):
    if num_boxes >= 40:
        return 10
    if num_boxes >= 30:
        return 8
    return 6

def create_new_room_dict(code, host_name, max_players, save_json):
    clean_name = host_name.strip()[:16] or "Host"
    max_p = max(0, int(max_players))
    limit_label = "Unlimited" if max_p == 0 else str(max_p)
    return {
        "code": code,
        "started": False,
        "shop_open": False,
        "ended": False,
        "save_json": bool(save_json),
        "exported_json": None,
        "max_players": max_p,
        "num_boxes": 20,
        "floor": 1,
        "turn_idx": 0,
        "turn_deadline": 0,
        "last_active": time.time(),
        "players": [{
            "name": clean_name, "score": 0, "attempts": 6,
            "shields": 0, "emps": 0, "alive": True
        }],
        "display": ["?"] * 20,
        "actual": [0] * 20,
        "treasure": 0,
        "log": [f"Room {code} opened by {clean_name} (Limit: {limit_label})! Waiting for players..."],
    }

def setup_floor_in_c(room):
    num_boxes = get_dynamic_board_size(len(room["players"]))
    room["num_boxes"] = num_boxes

    # Scale starting hearts on Floor 1 to match larger vaults
    if room["floor"] == 1:
        hearts = get_starting_hearts(num_boxes)
        for p in room["players"]:
            p["attempts"] = hearts

    # Seed C RNG and build dynamic board
    c_engine.web_setup_board(room["floor"])
    base_traps = max(4, num_boxes // 4)
    num_traps = min(base_traps + (room["floor"] - 1) * (num_boxes // 20), int(num_boxes * 0.6))

    actual = [0] * num_boxes
    treasure = random.randrange(num_boxes)
    actual[treasure] = 1

    # Place 1 Cursed Idol (or 2 on 40-box boards)
    idol_count = 2 if num_boxes >= 40 else 1
    for _ in range(idol_count):
        while True:
            idx = random.randrange(num_boxes)
            if actual[idx] == 0:
                actual[idx] = 4
                break

    # Place Traps
    placed = 0
    while placed < num_traps:
        idx = random.randrange(num_boxes)
        if actual[idx] == 0:
            actual[idx] = 2
            placed += 1

    room["actual"] = actual
    room["treasure"] = treasure
    room["display"] = ["?"] * num_boxes
    room["turn_deadline"] = time.time() + TURN_LIMIT

def count_adjacent_hazards(actual_board, idx, cols=5):
    num_boxes = len(actual_board)
    count = 0
    row = idx // cols
    for n in (idx - 1, idx + 1):
        if 0 <= n < num_boxes and (n // cols) == row and actual_board[n] in (2, 3):
            count += 1
    for n in (idx - cols, idx + cols):
        if 0 <= n < num_boxes and actual_board[n] in (2, 3):
            count += 1
    return count

def get_radar_hint(treasure_idx, box_idx):
    dist = abs(treasure_idx - box_idx)
    if dist <= 2:
        return "🔥 SUPER CLOSE!"
    if dist <= 6:
        return "🌡️ GETTING WARM!"
    return "❄️ FAR AWAY!"

def execute_emp_scan(room, p_idx):
    p = room["players"][p_idx]
    if p["emps"] <= 0:
        return
    p["emps"] -= 1
    num_boxes = len(room["actual"])
    hidden = [i for i in range(num_boxes) if room["display"][i] == "?" and room["actual"][i] == 0]
    chosen = random.sample(hidden, min(3, len(hidden)))
    for box in chosen:
        room["display"][box] = str(count_adjacent_hazards(room["actual"], box))
    room["log"].insert(0, f"📡 {p['name']} scanned {len(chosen)} safe boxes!")
    room["turn_deadline"] = time.time() + TURN_LIMIT

def process_shop_purchase(room, p_idx, item):
    p = room["players"][p_idx]
    if not p["alive"]:
        return
    if item == "shield" and p["score"] >= 400:
        p["score"] -= 400
        p["shields"] += 1
        room["log"].insert(0, f"🛡️ {p['name']} got a Bomb Shield!")
    elif item == "emp" and p["score"] >= 300:
        p["score"] -= 300
        p["emps"] += 1
        room["log"].insert(0, f"📡 {p['name']} got a Safe Scanner!")
    elif item == "flares" and p["score"] >= 350:
        p["score"] -= 350
        p["attempts"] += 2
        room["log"].insert(0, f"❤️ {p['name']} got +2 Hearts!")

def finalize_and_export_room(room, reason):
    if room["ended"]:
        return
    room["ended"] = True
    room["shop_open"] = False
    room["log"].insert(0, f"🏁 GAME OVER: {reason}")

    ranked = sorted(room["players"], key=lambda x: x["score"], reverse=True)
    if ranked:
        c_engine.web_record_highscore(ranked[0]["score"], room["floor"])

    export_data = {
        "game_code": room["code"],
        "floor_reached": room["floor"],
        "reason": reason,
        "leaderboard": ranked,
    }
    room["exported_json"] = export_data

    if room["save_json"]:
        filename = f"match_results_{room['code']}.json"
        export_path = os.path.join(BASE_DIR, filename)
        with open(export_path, "w", encoding="utf-8") as f:
            json.dump(export_data, f, indent=2)
        room["log"].insert(0, f"💾 Saved {filename}!")
    else:
        room["log"].insert(0, "🚫 Host chose NOT to save JSON file.")

def advance_room_turn(room):
    alive = [i for i, p in enumerate(room["players"]) if p["alive"]]
    if not alive:
        finalize_and_export_room(room, "Everyone ran out of hearts!")
        return
    for _ in range(len(room["players"])):
        room["turn_idx"] = (room["turn_idx"] + 1) % len(room["players"])
        if room["players"][room["turn_idx"]]["alive"]:
            break
    room["turn_deadline"] = time.time() + TURN_LIMIT

def check_room_timeout(room):
    if not room["started"] or room["shop_open"] or room["ended"]:
        return
    if time.time() > room["turn_deadline"]:
        p = room["players"][room["turn_idx"]]
        p["attempts"] -= 1
        room["log"].insert(0, f"⏰ {p['name']} took too long! Lost 1 heart.")
        if p["attempts"] <= 0:
            p["attempts"] = 0
            p["alive"] = False
            room["log"].insert(0, f"💤 {p['name']} is out of hearts!")
        advance_room_turn(room)

def resolve_box_guess(room, p_idx, box):
    check_room_timeout(room)
    num_boxes = len(room["actual"])
    if box is None or box < 0 or box >= num_boxes or room["display"][box] != "?":
        return

    p = room["players"][p_idx]
    fast = 100 if (room["turn_deadline"] - time.time()) >= (TURN_LIMIT - 3) else 0
    content = room["actual"][box]

    if content == 1:  # TREASURE
        room["display"][box] = "$"
        pts = (p["attempts"] * 200 * room["floor"]) + fast
        p["score"] += pts
        for pl in room["players"]:
            if pl["alive"]:
                pl["attempts"] += 2
        room["shop_open"] = True
        room["log"].insert(0, f"🏆 {p['name']} found the GOLD (+{pts} pts)! Shop is open!")

    elif content in (2, 3):  # TRAP / CLUSTER
        room["display"][box] = "!"
        if p["shields"] > 0:
            p["shields"] -= 1
            room["log"].insert(0, f"🛡️ {p['name']} hit a bomb, but their Shield saved them!")
        else:
            p["attempts"] -= 2
            room["log"].insert(0, f"💥 BOOM! {p['name']} hit a bomb (-2 hearts)!")
            if p["attempts"] <= 0:
                p["attempts"] = 0
                p["alive"] = False
                room["log"].insert(0, f"💤 {p['name']} is out of hearts!")
        advance_room_turn(room)

    elif content == 4:  # CURSED IDOL
        room["display"][box] = "&"
        p["score"] += 500 + fast
        p["attempts"] += 1
        for i in range(num_boxes):
            if room["display"][i].isdigit():
                room["display"][i] = "#"
        room["log"].insert(0, f"🔮 {p['name']} found a Magic Idol (+500 pts, numbers scrambled)!")
        advance_room_turn(room)

    else:  # EMPTY
        adj = count_adjacent_hazards(room["actual"], box)
        room["display"][box] = str(adj)
        p["attempts"] -= 1
        p["score"] += fast
        hint = get_radar_hint(room["treasure"], box)
        bonus_txt = " (+100 Fast Bonus!)" if fast else ""
        room["log"].insert(0, f"🔍 {p['name']} checked #{box}: {adj} bombs touching it | {hint}{bonus_txt}")
        if p["attempts"] <= 0:
            p["attempts"] = 0
            p["alive"] = False
            room["log"].insert(0, f"💤 {p['name']} ran out of hearts!")
        advance_room_turn(room)
