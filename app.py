"""Flask application with SocketIO for real-time multi-agent game generation."""
import hashlib
import json
import os
import uuid
import threading
from datetime import datetime

from flask import Flask, render_template, request, jsonify, send_from_directory, session
from flask_socketio import SocketIO, emit

import config
from agents import orchestrator
from llm_client import llm

app = Flask(__name__,
            template_folder="templates",
            static_folder="static")
app.config["SECRET_KEY"] = "game-gen-secret-" + str(uuid.uuid4())[:8]
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

os.makedirs(config.OUTPUT_DIR, exist_ok=True)
os.makedirs(config.USER_DATA_DIR, exist_ok=True)

# In-memory store: game_id -> full context (html, spec, design, visuals, etc.)
game_store = {}
current_user = None
users_lock = threading.Lock()


# ── User auth helpers ──────────────────────────────────────────

def _hash_password(password, salt=None):
    if salt is None:
        salt = os.urandom(32)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return key.hex(), salt.hex()


def _load_users():
    if not os.path.exists(config.USERS_FILE):
        return {}
    with open(config.USERS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}


def _save_users(users):
    with users_lock:
        with open(config.USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)


def _user_game_dir(username):
    d = os.path.join(config.USER_DATA_DIR, username, "games")
    os.makedirs(d, exist_ok=True)
    return d


def _save_game(game_id: str, result: dict, description: str, messages: list = None):
    """Save generated game to store and disk."""
    html_code = result.get("html_code", "")
    output_path = os.path.join(config.OUTPUT_DIR, f"{game_id}.html")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_code)

    entry = {
        "id": game_id,
        "title": result.get("title", "Game"),
        "game_type": result.get("game_type", "custom"),
        "description": description,
        "html_code": html_code,
        "spec": result.get("spec", {}),
        "design": result.get("design", {}),
        "visuals": result.get("visuals", {}),
        "created_at": datetime.now().isoformat(),
        "version": 1,
        "messages": messages or [],
    }
    game_store[game_id] = entry

    # Save to user folder if logged in
    global current_user
    if current_user:
        user_dir = _user_game_dir(current_user)
        user_path = os.path.join(user_dir, f"{game_id}.json")
        with open(user_path, "w", encoding="utf-8") as f:
            json.dump(entry, f, ensure_ascii=False, indent=2)

    # Evict oldest if over limit
    while len(game_store) > config.MAX_HISTORY:
        oldest = sorted(game_store.keys(), key=lambda k: game_store[k]["created_at"])[0]
        _remove_game(oldest)


def _remove_game(game_id):
    """Remove a game from store and disk."""
    if game_id not in game_store:
        return
    old_path = os.path.join(config.OUTPUT_DIR, f"{game_id}.html")
    if os.path.exists(old_path):
        os.remove(old_path)
    global current_user
    if current_user:
        user_path = os.path.join(_user_game_dir(current_user), f"{game_id}.json")
        if os.path.exists(user_path):
            os.remove(user_path)
    del game_store[game_id]


def _load_user_games(username):
    """Load a user's saved games into game_store."""
    global current_user, game_store
    game_store.clear()
    current_user = username
    user_dir = _user_game_dir(username)
    if not os.path.exists(user_dir):
        return
    for fname in os.listdir(user_dir):
        if not fname.endswith(".json"):
            continue
        fpath = os.path.join(user_dir, fname)
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                entry = json.load(f)
            game_id = fname[:-5]
            game_store[game_id] = entry
        except (json.JSONDecodeError, IOError):
            pass


def _emit_result(game_id: str, result: dict):
    """Emit generation_complete with preview/download URLs."""
    emit("generation_complete", {
        "game_id": game_id,
        "title": result.get("title", "Game"),
        "game_type": result.get("game_type", "custom"),
        "preview_url": f"/preview/{game_id}",
        "download_url": f"/download/{game_id}",
    })


# ── Auth routes ────────────────────────────────────────────────

@app.route("/api/user/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"ok": False, "error": "用户名和密码不能为空"}), 400
    if len(username) < 2 or len(username) > 32:
        return jsonify({"ok": False, "error": "用户名需要 2-32 个字符"}), 400
    if len(password) < 3:
        return jsonify({"ok": False, "error": "密码至少需要 3 个字符"}), 400

    users = _load_users()
    if username in users:
        return jsonify({"ok": False, "error": "用户名已存在"}), 409

    key_hex, salt_hex = _hash_password(password)
    users[username] = {
        "password_hash": key_hex,
        "salt": salt_hex,
        "created_at": datetime.now().isoformat(),
    }
    _save_users(users)
    os.makedirs(_user_game_dir(username), exist_ok=True)
    _load_user_games(username)
    return jsonify({"ok": True, "username": username, "game_count": len(game_store)})


@app.route("/api/user/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"ok": False, "error": "用户名和密码不能为空"}), 400

    users = _load_users()
    if username not in users:
        return jsonify({"ok": False, "error": "用户不存在"}), 404

    u = users[username]
    key_hex, _ = _hash_password(password, bytes.fromhex(u["salt"]))
    if key_hex != u["password_hash"]:
        return jsonify({"ok": False, "error": "密码错误"}), 401

    _load_user_games(username)
    return jsonify({"ok": True, "username": username, "game_count": len(game_store)})


@app.route("/api/user/logout", methods=["POST"])
def logout():
    global current_user, game_store
    current_user = None
    game_store.clear()
    return jsonify({"ok": True})


@app.route("/api/user/status")
def user_status():
    return jsonify({
        "logged_in": current_user is not None,
        "username": current_user,
        "game_count": len(game_store),
    })


@app.route("/api/user/games", methods=["DELETE"])
def delete_user_game():
    game_id = request.args.get("id", "").strip()
    if not game_id or game_id not in game_store:
        return jsonify({"ok": False, "error": "游戏不存在"}), 404
    _remove_game(game_id)
    return jsonify({"ok": True})


# ── Page routes ────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/config")
def get_config():
    cfg = llm.get_config()
    return jsonify({
        "llm_enabled": cfg["enabled"],
        "llm_provider": cfg["provider"],
        "llm_model": cfg["model"],
        "llm_api_base": cfg["api_base"],
        "has_key": cfg["has_key"],
        "mode": "LLM增强模式" if cfg["enabled"] else "模板模式",
    })


@app.route("/api/config", methods=["POST"])
def update_config():
    data = request.get_json() or {}
    provider = data.get("provider", "").strip()
    model = data.get("model", "").strip()
    api_key = data.get("api_key", "").strip()
    api_base = data.get("api_base", "").strip()

    llm.reconfigure(
        provider=provider or None,
        model=model or None,
        api_key=api_key or None,
        api_base=api_base or None,
    )

    cfg = llm.get_config()
    return jsonify({
        "ok": True,
        "llm_enabled": cfg["enabled"],
        "llm_provider": cfg["provider"],
        "llm_model": cfg["model"],
        "mode": "LLM增强模式" if cfg["enabled"] else "模板模式",
    })


@app.route("/preview/<game_id>")
def preview_game(game_id):
    if game_id in game_store:
        return game_store[game_id]["html_code"]
    output_path = os.path.join(config.OUTPUT_DIR, f"{game_id}.html")
    if os.path.exists(output_path):
        with open(output_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h2>Game not found</h2>", 404


@app.route("/download/<game_id>")
def download_game(game_id):
    if game_id in game_store:
        filename = f"{game_store[game_id]['title'].replace(' ', '_')}.html"
        return send_from_directory(
            config.OUTPUT_DIR, f"{game_id}.html",
            as_attachment=True, download_name=filename
        )
    return "Not found", 404


@app.route("/api/history")
def api_history():
    return jsonify(sorted(game_store.values(), key=lambda g: g["created_at"], reverse=True))


@app.route("/api/chat/<game_id>")
def api_chat_messages(game_id):
    """Get all messages for a game/conversation."""
    if game_id in game_store:
        return jsonify({
            "game_id": game_id,
            "title": game_store[game_id].get("title", ""),
            "messages": game_store[game_id].get("messages", []),
        })
    return jsonify({"error": "Game not found"}), 404


@app.route("/api/conversations/new", methods=["POST"])
def new_conversation():
    """Create a new empty conversation placeholder."""
    data = request.get_json() or {}
    title = data.get("title", "新对话").strip() or "新对话"

    conv_id = str(uuid.uuid4())[:8]
    entry = {
        "id": conv_id,
        "title": title,
        "game_type": "draft",
        "description": "",
        "html_code": "",
        "spec": {},
        "design": {},
        "visuals": {},
        "created_at": datetime.now().isoformat(),
        "version": 0,
        "messages": [],
    }
    game_store[conv_id] = entry

    global current_user
    if current_user:
        user_dir = _user_game_dir(current_user)
        user_path = os.path.join(user_dir, f"{conv_id}.json")
        with open(user_path, "w", encoding="utf-8") as f:
            json.dump(entry, f, ensure_ascii=False, indent=2)

    return jsonify({"ok": True, "conversation_id": conv_id})


@app.route("/api/conversations/<conv_id>", methods=["DELETE"])
def delete_conversation(conv_id):
    """Delete a conversation and its associated game."""
    if conv_id in game_store:
        _remove_game(conv_id)
        return jsonify({"ok": True})
    return jsonify({"error": "Conversation not found"}), 404


# ── SocketIO handlers ──────────────────────────────────────────

@socketio.on("generate_game")
def handle_generate(data):
    description = data.get("description", "").strip()
    if not description:
        emit("log", {"agent": "system", "status": "error", "message": "请输入游戏描述。"})
        return
    if len(description) < 3:
        emit("log", {"agent": "system", "status": "error", "message": "描述太短，请更具体地描述你想要创建的游戏。"})
        return

    messages = []

    def emit_log(agent, status, message):
        msg = {"agent": agent, "status": status, "message": message,
               "timestamp": datetime.now().isoformat()}
        messages.append(msg)
        emit("log", msg)

    try:
        max_retries = int(data.get("max_retries", 2))
        result = orchestrator.generate(description, emit_log, max_retries=max_retries)
        game_id = str(uuid.uuid4())[:8]
        _save_game(game_id, result, description, messages=messages)
        _emit_result(game_id, result)
    except Exception as e:
        emit("log", {"agent": "system", "status": "error", "message": f"生成失败: {str(e)}"})


@socketio.on("improve_game")
def handle_improve(data):
    """Iteratively improve an existing game based on user feedback."""
    game_id = data.get("game_id", "").strip()
    feedback = data.get("feedback", "").strip()

    if not game_id or game_id not in game_store:
        emit("log", {"agent": "system", "status": "error", "message": "找不到要改进的游戏，请先生成一个游戏。"})
        return
    if not feedback:
        emit("log", {"agent": "system", "status": "error", "message": "请输入改进意见。"})
        return

    ctx = game_store[game_id]
    messages = []

    def emit_log(agent, status, message):
        msg = {"agent": agent, "status": status, "message": message,
               "timestamp": datetime.now().isoformat()}
        messages.append(msg)
        emit("log", msg)

    try:
        max_retries = int(data.get("max_retries", 2))
        result = orchestrator.improve(ctx, feedback, emit_log, max_retries=max_retries)

        # Update the existing game entry in-place
        html_code = result.get("html_code", "")
        ctx["html_code"] = html_code
        ctx["spec"] = result.get("spec", ctx.get("spec", {}))
        ctx["design"] = result.get("design", ctx.get("design", {}))
        ctx["visuals"] = result.get("visuals", ctx.get("visuals", {}))
        ctx["version"] = ctx.get("version", 1) + 1

        # Append new messages to existing history
        existing_msgs = ctx.get("messages", [])
        ctx["messages"] = existing_msgs + messages

        output_path = os.path.join(config.OUTPUT_DIR, f"{game_id}.html")
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_code)

        # Update user save
        global current_user
        if current_user:
            user_path = os.path.join(_user_game_dir(current_user), f"{game_id}.json")
            with open(user_path, "w", encoding="utf-8") as f:
                json.dump(ctx, f, ensure_ascii=False, indent=2)

        _emit_result(game_id, result)
    except Exception as e:
        emit("log", {"agent": "system", "status": "error", "message": f"改进失败: {str(e)}"})


@socketio.on("get_history")
def handle_get_history():
    history = sorted(game_store.values(), key=lambda g: g["created_at"], reverse=True)
    emit("history", [{
        "id": g["id"],
        "title": g["title"],
        "game_type": g["game_type"],
        "description": g["description"][:60],
        "created_at": g["created_at"],
        "version": g.get("version", 1),
        "message_count": len(g.get("messages", [])),
    } for g in history])


@socketio.on("delete_game")
def handle_delete_game(data):
    game_id = data.get("game_id", "").strip()
    if game_id and game_id in game_store:
        _remove_game(game_id)
        emit("log", {"agent": "system", "status": "info", "message": f"游戏 {game_id} 已删除"})
        handle_get_history()


if __name__ == "__main__":
    print(f"Server starting at http://{config.HOST}:{config.PORT}")
    socketio.run(app, host=config.HOST, port=config.PORT, debug=config.DEBUG)
