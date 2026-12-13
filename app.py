import base64
import json
import re
import shutil
import threading
import time
import webbrowser
from pathlib import Path

import cv2
import numpy as np
from flask import Flask, jsonify, request, send_from_directory

import stylize as stylize_mod
from stylize import stylize
from secret import load_key
from signature import add_name

BASE = Path(__file__).parent
CAPTURES = BASE / "captures"
CAPTURES.mkdir(exist_ok=True)
GALLERY = CAPTURES / "gallery.json"

app = Flask(__name__, static_folder="static", static_url_path="")


@app.after_request
def no_cache(resp):
    # عشان أي تعديل في الواجهة يظهر على طول من غير ما المتصفح يفضل على نسخة قديمة
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.get("/")
def index():
    return app.send_static_file("index.html")


def load_gallery():
    if not GALLERY.exists():
        return []
    return json.loads(GALLERY.read_text(encoding="utf-8"))


def decode(data_url):
    raw = base64.b64decode(data_url.split(",", 1)[1])
    return cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)


# The app password: typed once when the booth page opens; it unlocks the AI key (key.enc) until
# the app is closed. Reloading the page does not ask again.
@app.get("/api/locked")
def api_locked():
    return jsonify(locked=not stylize_mod.OPENROUTER_API_KEY)


@app.post("/api/unlock")
def api_unlock():
    key = load_key(str(request.get_json(force=True).get("password", "")))
    if not key:
        return jsonify(error="Wrong password"), 403
    stylize_mod.set_key(key)
    return jsonify(ok=True)


@app.post("/api/sketch")
def api_sketch():
    if not stylize_mod.OPENROUTER_API_KEY:
        return jsonify(error="The app is locked: reload the page and type the password"), 423
    data = request.get_json(force=True)
    img = decode(data["image"])
    if img is None:
        return jsonify(error="bad image"), 400

    stamp = time.strftime("%Y%m%d_%H%M%S")
    cv2.imwrite(str(CAPTURES / f"photo_{stamp}.jpg"), img)

    style = data.get("style", "portrait")
    try:
        out, used = stylize(img, style)
    except Exception as e:
        print("AI failed:", e)
        return jsonify(error=str(e)), 502
    print(f"sketch made with {used} ({style})")
    person = re.sub(r"[^A-Za-z '\-]", "", data.get("name", ""))[:16]
    out = add_name(out, person)
    name = f"sketch_{stamp}.png"
    cv2.imwrite(str(CAPTURES / name), out)
    shutil.copyfile(CAPTURES / name, CAPTURES / "latest_sketch.png")

    gallery = load_gallery()
    gallery.append({"file": name, "time": stamp})
    GALLERY.write_text(json.dumps(gallery, indent=1), encoding="utf-8")

    return jsonify(url=f"/captures/{name}", model=used)


@app.get("/api/gallery")
def api_gallery():
    gallery = load_gallery()
    today = time.strftime("%Y%m%d")
    recent = [f"/captures/{g['file']}" for g in reversed(gallery[-6:])]
    return jsonify(today=sum(g["time"].startswith(today) for g in gallery), recent=recent)


@app.get("/captures/<path:name>")
def captures(name):
    return send_from_directory(CAPTURES, name)


if __name__ == "__main__":
    threading.Timer(1.0, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    app.run(host="127.0.0.1", port=5000)
