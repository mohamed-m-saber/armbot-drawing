import base64
import json
import urllib.request
from pathlib import Path

import cv2
import numpy as np

BASE = Path(__file__).parent
URL = "https://openrouter.ai/api/v1/chat/completions"

# The key is not written here: it is kept encrypted in key.enc (secret.py) and set by the app
# when the password is typed in, once each time the app is opened.
OPENROUTER_API_KEY = None


def set_key(key):
    global OPENROUTER_API_KEY
    OPENROUTER_API_KEY = key

LITE = "google/gemini-3.1-flash-lite-image"
FLASH = "google/gemini-3.1-flash-image"

# كل ستايل بموديله: البورتريه محتاج شبه أدق، والكاريكاتير الأرخص كفاية
# الأول في القايمة هو اللي بيتجرب، والتاني لو الأول فشل
MODELS = {
    "portrait": [FLASH, LITE],
    "caricature": [LITE, FLASH],
    "stencil": [FLASH, LITE],
}


# أصغر تفصيلة الدراع يقدر يرسمها (بالبكسل في صورة عرضها ~900)
CLEANUP = {
    "portrait": {"gap": 0, "min_area": 20},
    "caricature": {"gap": 0, "min_area": 20},
    "stencil": {"gap": 0, "min_area": 20},
}


def to_black_white(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return bw


def remove_small(mask, min_area):
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    keep = stats[:, cv2.CC_STAT_AREA] >= min_area
    keep[0] = False
    return (keep[labels] * 255).astype(np.uint8)


def plotter_clean(bw, gap, min_area):
    """يقفل الفتحات البيضا الأضيق من سن القلم ويشيل النقط والجزر الصغيرة."""
    ink = 255 - bw
    if gap:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (gap, gap))
        ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, k)
    ink = remove_small(ink, min_area)
    ink = 255 - remove_small(255 - ink, min_area)
    ink = cv2.GaussianBlur(ink, (0, 0), 1.2)
    _, ink = cv2.threshold(ink, 127, 255, cv2.THRESH_BINARY)
    return 255 - ink


def call_model(model, data_url, prompt):
    if not OPENROUTER_API_KEY:
        raise RuntimeError("locked: type the app password first")
    body = {
        "model": model,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": data_url}},
            ],
        }],
        "modalities": ["image", "text"],
        "image_config": {"aspect_ratio": "3:4"},
        "usage": {"include": True},
    }
    req = urllib.request.Request(
        URL,
        data=json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        res = json.load(r)

    usage = res.get("usage") or {}
    print(f"[{model}] tokens out={usage.get('completion_tokens')} cost=${usage.get('cost')}")

    images = res["choices"][0]["message"].get("images") or []
    if not images:
        raise RuntimeError("no image in response")
    raw = base64.b64decode(images[0]["image_url"]["url"].split(",", 1)[1])
    img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError("could not decode image")
    return img


STYLES = ("portrait", "caricature", "stencil")


def stylize(img, style="portrait"):
    if style not in STYLES:
        style = "portrait"
    prompt = (BASE / f"prompt_{style}.txt").read_text(encoding="utf-8")
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 92])
    data_url = "data:image/jpeg;base64," + base64.b64encode(buf).decode()

    errors = []
    for model in MODELS[style]:
        try:
            bw = to_black_white(call_model(model, data_url, prompt))
            return plotter_clean(bw, **CLEANUP[style]), model
        except Exception as e:
            print(f"[{model}] failed: {e}")
            errors.append(f"{model}: {e}")
    raise RuntimeError("; ".join(errors))
