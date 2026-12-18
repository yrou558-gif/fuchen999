# app.py（Flask 後端主程式）
import os
import re
import threading
import time

from flask import Flask, jsonify, render_template, request

from game_data import CULTURE_CARDS, ECOLOGY_CARDS, EVENT_CARDS, SKILL_CARDS
from game_logic import TainanBoardGame

app = Flask(__name__)

# 每位訪客（瀏覽器）各自擁有獨立的遊戲，以前端產生的 X-Game-Id 區分。
# 遊戲存在記憶體中，所以 Render 上請維持單一 worker（見 render.yaml）。
GAMES = {}  # game_id -> {"game": TainanBoardGame, "seen": timestamp}
LOCK = threading.Lock()
TTL_SECONDS = 3 * 60 * 60
MAX_GAMES = 500
ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


def _cleanup(now):
    for gid in [g for g, v in GAMES.items() if now - v["seen"] > TTL_SECONDS]:
        del GAMES[gid]
    if len(GAMES) > MAX_GAMES:
        oldest = sorted(GAMES, key=lambda g: GAMES[g]["seen"])
        for gid in oldest[: len(GAMES) - MAX_GAMES]:
            del GAMES[gid]


def _game_id():
    gid = request.headers.get("X-Game-Id", "")
    return gid if ID_PATTERN.match(gid) else None


def _get_game(gid, num_players=None):
    now = time.time()
    with LOCK:
        _cleanup(now)
        entry = GAMES.get(gid)
        if entry is None or num_players is not None:
            entry = {"game": TainanBoardGame(num_players=num_players or 2), "seen": now}
            GAMES[gid] = entry
        entry["seen"] = now
        return entry["game"]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/healthz")
def healthz():
    return "ok"


@app.route("/api/state", methods=["GET"])
def get_state():
    gid = _game_id()
    if not gid:
        return jsonify({"error": "缺少或無效的 X-Game-Id"}), 400
    game = _get_game(gid)
    with LOCK:
        return jsonify(game.get_state())


@app.route("/api/new_game", methods=["POST"])
def new_game():
    gid = _game_id()
    if not gid:
        return jsonify({"error": "缺少或無效的 X-Game-Id"}), 400
    data = request.get_json(silent=True) or {}
    try:
        num_players = int(data.get("num_players", 2))
    except (TypeError, ValueError):
        return jsonify({"error": "num_players 必須是數字"}), 400
    game = _get_game(gid, num_players=num_players)
    with LOCK:
        return jsonify(game.get_state())


@app.route("/api/play_card", methods=["POST"])
def play_card():
    gid = _game_id()
    if not gid:
        return jsonify({"error": "缺少或無效的 X-Game-Id"}), 400
    data = request.get_json(silent=True) or {}
    card_index = data.get("card_index")
    target = data.get("target_player_id")
    if card_index is None:
        return jsonify({"error": "缺少 card_index"}), 400
    try:
        card_index = int(card_index)
        target = None if target is None else int(target)
    except (TypeError, ValueError):
        return jsonify({"error": "參數格式錯誤"}), 400
    game = _get_game(gid)
    if target is not None and not 0 <= target < game.num_players:
        return jsonify({"error": "無效的目標玩家"}), 400
    with LOCK:
        result = game.play_card(card_index, target)
    if "error" in result:
        return jsonify(result), 400
    return jsonify(result)


@app.route("/api/codex", methods=["GET"])
def get_codex():
    return jsonify(
        {
            "ecology": ECOLOGY_CARDS,
            "culture": CULTURE_CARDS,
            "skill": SKILL_CARDS,
            "event": EVENT_CARDS,
        }
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
