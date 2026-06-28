import os
from pathlib import Path

import requests
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

BASE_DIR = Path(__file__).resolve().parent

try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
except ImportError:
    pass
app = Flask(__name__, static_folder=str(BASE_DIR), static_url_path="")
CORS(app)

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
API_URL = "https://api.deepseek.com/chat/completions"
REQUEST_TIMEOUT = 15

FALLBACK_QUOTE = (
    "哎呀，似乎网络开小差了，没能连上 AI 大脑。"
    "不过你刚才认真专注的样子特别棒，好好休息一下吧！"
)


def log(msg: str) -> None:
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode("gbk", errors="replace").decode("gbk"))


@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/api/ai-quote", methods=["POST"])
def get_ai_commentary():
    data = request.get_json(silent=True) or {}
    task_name = data.get("task", "一些神秘的事情")
    log(f"收到任务: {task_name}，正在请求 DeepSeek...")

    if not DEEPSEEK_API_KEY:
        log("错误: 未配置 DEEPSEEK_API_KEY 环境变量")
        return jsonify({"status": "error", "quote": FALLBACK_QUOTE}), 500

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": (
                    "你是一个温柔、极具同理心且充满人情味的专属AI导师。"
                    "主人刚刚非常努力地完成了一项任务。"
                    "请针对他具体完成的任务内容，用温暖、鼓励的语气写一句50字以内的评价，"
                    "像老朋友一样肯定他的付出，必须和任务强关联。"
                    "直接输出评价内容，并在结尾加一个可爱的emoji。"
                ),
            },
            {"role": "user", "content": f"我刚刚完成了这个任务：『{task_name}』"},
        ],
        "stream": False,
    }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
    }

    try:
        response = requests.post(
            API_URL, json=payload, headers=headers, timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
        response_data = response.json()

        choices = response_data.get("choices") or []
        if not choices:
            raise ValueError("API 返回为空")

        ai_reply = choices[0]["message"]["content"].strip()
        log(f"DeepSeek 响应成功: {ai_reply}")
        return jsonify({"status": "success", "quote": ai_reply})

    except requests.Timeout:
        log("错误: DeepSeek 请求超时")
        return jsonify({"status": "error", "quote": FALLBACK_QUOTE}), 504
    except (requests.RequestException, KeyError, IndexError, ValueError) as e:
        log(f"发生错误: {e}")
        return jsonify({"status": "error", "quote": FALLBACK_QUOTE}), 500


if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    port = int(os.environ.get("PORT", 5000))
    print(f"Skyline timer running -> http://127.0.0.1:{port}")
    if not DEEPSEEK_API_KEY:
        print("WARNING: DEEPSEEK_API_KEY not set, AI quotes will use fallback text")
    app.run(debug=debug, host="0.0.0.0", port=port)
