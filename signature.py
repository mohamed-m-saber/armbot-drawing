from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = Path(__file__).parent / "fonts" / "Fredoka.ttf"
BAND = 0.17


def load_font(size):
    font = ImageFont.truetype(str(FONT), size)
    font.set_variation_by_name("Bold")
    return font


def outlined_name(name, max_w, max_h):
    """الاسم بحروف مفرّغة: حدود الحرف بس، عشان القلم يمشي عليها مرة واحدة."""
    size = int(max_h * 0.95)
    font = load_font(size)
    while font.getlength(name) > max_w and size > 10:
        size -= 2
        font = load_font(size)

    stroke = max(3, size // 18)
    l, t, r, b = font.getbbox(name, stroke_width=stroke)
    layer = Image.new("L", (r - l, b - t), 0)
    draw = ImageDraw.Draw(layer)
    draw.text((-l, -t), name, font=font, fill=255, stroke_width=stroke, stroke_fill=255)
    draw.text((-l, -t), name, font=font, fill=0)
    return np.array(layer) > 100


def add_name(img, name):
    """يحط الاسم فوق في النص، والرسمة تصغر وتنزل تحته."""
    name = " ".join(name.split())
    if not name:
        return img
    h, w = img.shape[:2]
    band = int(h * BAND)

    out = np.full((h, w), 255, np.uint8)
    sh = h - band
    sw = int(w * sh / h)
    small = cv2.resize(img, (sw, sh), interpolation=cv2.INTER_AREA)
    _, small = cv2.threshold(small, 127, 255, cv2.THRESH_BINARY)
    x0 = (w - sw) // 2
    out[band:, x0:x0 + sw] = small

    mask = outlined_name(name, int(w * 0.84), int(band * 0.8))
    mh, mw = mask.shape
    y, x = (band - mh) // 2 + int(band * 0.06), (w - mw) // 2
    out[y:y + mh, x:x + mw][mask] = 0
    return out
