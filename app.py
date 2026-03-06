"""
Aion2 캐릭터 크롤러 - Flask 웹 GUI
python app.py 실행 후 http://localhost:5050 접속
"""
import csv
import io
import json
import os
import sys
import webbrowser
import threading
from flask import Flask, render_template, request, jsonify, Response
from crawler import SERVERS, get_full_character_data

# PyInstaller로 빌드 시 경로 처리
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
    TEMPLATE_DIR = os.path.join(sys._MEIPASS, 'templates')
    app = Flask(__name__, template_folder=TEMPLATE_DIR)
else:
    BASE_DIR = os.path.dirname(__file__)
    app = Flask(__name__)

CHARACTERS_FILE = os.path.join(BASE_DIR, "characters.json")


def load_characters():
    if os.path.exists(CHARACTERS_FILE):
        with open(CHARACTERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_characters(chars):
    with open(CHARACTERS_FILE, "w", encoding="utf-8") as f:
        json.dump(chars, f, ensure_ascii=False, indent=2)


@app.route("/")
def index():
    return render_template("index.html", servers=SERVERS)


@app.route("/characters", methods=["GET"])
def get_characters():
    return jsonify(load_characters())


@app.route("/characters", methods=["POST"])
def add_character():
    data = request.json
    server_id = int(data.get("server_id", 0))
    nickname = data.get("nickname", "").strip()
    if not nickname or not server_id:
        return jsonify({"error": "서버와 닉네임을 입력해주세요."}), 400

    chars = load_characters()
    # 중복 체크
    for c in chars:
        if c["server_id"] == server_id and c["nickname"] == nickname:
            return jsonify({"error": "이미 등록된 캐릭터입니다."}), 400

    chars.append({
        "server_id": server_id,
        "nickname": nickname,
        "server_name": SERVERS.get(server_id, str(server_id)),
    })
    save_characters(chars)
    return jsonify({"success": True})


@app.route("/characters/delete", methods=["POST"])
def delete_character():
    data = request.json
    server_id = int(data.get("server_id", 0))
    nickname = data.get("nickname", "").strip()

    chars = load_characters()
    chars = [c for c in chars if not (c["server_id"] == server_id and c["nickname"] == nickname)]
    save_characters(chars)
    return jsonify({"success": True})


@app.route("/search", methods=["POST"])
def search():
    server_id = int(request.form.get("server_id", 1017))
    nickname = request.form.get("nickname", "").strip()
    if not nickname:
        return jsonify({"error": "닉네임을 입력해주세요."}), 400

    result = get_full_character_data(server_id, nickname)
    if not result:
        return jsonify({"error": f"'{nickname}' 캐릭터를 찾을 수 없습니다."}), 404

    return jsonify(result)


@app.route("/refresh_all", methods=["POST"])
def refresh_all():
    """등록된 모든 캐릭터의 기본정보를 한번에 조회"""
    chars = load_characters()
    results = []
    for c in chars:
        data = get_full_character_data(c["server_id"], c["nickname"])
        if data:
            results.append(data)
        else:
            results.append({
                "basic": {
                    "닉네임": c["nickname"],
                    "서버": c.get("server_name", ""),
                    "종족": "-", "직업": "-", "레벨": "-",
                    "군단": "-", "전투점수": 0, "전투력": 0,
                    "서버랭킹": "-", "서버랭킹%": "-",
                    "아바타": "", "직업아이콘": "",
                },
                "error": "조회 실패",
            })
    return jsonify(results)


@app.route("/export_csv", methods=["POST"])
def export_csv():
    server_id = int(request.form.get("server_id", 1017))
    nickname = request.form.get("nickname", "").strip()

    result = get_full_character_data(server_id, nickname)
    if not result:
        return "캐릭터를 찾을 수 없습니다.", 404

    row = result["sheet_row"]
    output = io.StringIO()
    output.write('\ufeff')
    writer = csv.DictWriter(output, fieldnames=row.keys())
    writer.writeheader()
    writer.writerow(row)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={nickname}_data.csv"},
    )


if __name__ == "__main__":
    port = 5050
    is_frozen = getattr(sys, 'frozen', False)

    if is_frozen:
        # exe 실행 시 자동으로 브라우저 열기
        threading.Timer(1.5, lambda: webbrowser.open(f"http://localhost:{port}")).start()
        app.run(host="127.0.0.1", port=port, debug=False)
    else:
        app.run(debug=True, port=port)
