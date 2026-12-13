"""
The OpenRouter API key, kept encrypted in key.enc with the app's password, so the folder (or the
zip for another computer) can be shared without showing the key. The app asks for the password
once when it is opened (the booth page), then keeps the key in memory until it is closed.

Make or change key.enc:  python secret.py   (asks for the key and the password)
Uses only Python itself: PBKDF2 for the password, a SHA-256 key stream, an HMAC check.
"""
import base64, getpass, hashlib, hmac, json, os
from pathlib import Path

KEY_FILE = Path(__file__).parent / "key.enc"
ROUNDS = 200_000


def _keys(password, salt):
    k = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ROUNDS, dklen=64)
    return k[:32], k[32:]


def _stream(key, n):
    out, i = b"", 0
    while len(out) < n:
        out += hashlib.sha256(key + i.to_bytes(8, "big")).digest()
        i += 1
    return out[:n]


def encrypt(text, password):
    salt = os.urandom(16)
    ek, mk = _keys(password, salt)
    data = text.encode()
    ct = bytes(a ^ b for a, b in zip(data, _stream(ek, len(data))))
    tag = hmac.new(mk, salt + ct, hashlib.sha256).digest()
    b64 = lambda b: base64.b64encode(b).decode()
    return {"salt": b64(salt), "data": b64(ct), "check": b64(tag)}


def decrypt(box, password):
    """The key, or None when the password is wrong (or the file damaged)."""
    salt, ct, tag = (base64.b64decode(box[k]) for k in ("salt", "data", "check"))
    ek, mk = _keys(password, salt)
    if not hmac.compare_digest(hmac.new(mk, salt + ct, hashlib.sha256).digest(), tag):
        return None
    return bytes(a ^ b for a, b in zip(ct, _stream(ek, len(ct)))).decode()


def load_key(password):
    if not KEY_FILE.exists():
        return None
    return decrypt(json.loads(KEY_FILE.read_text(encoding="utf-8")), password)


if __name__ == "__main__":
    key = getpass.getpass("OpenRouter API key (sk-or-...): ").strip()
    pw = getpass.getpass("App password: ")
    if not key or not pw or pw != getpass.getpass("App password again: "):
        raise SystemExit("Nothing saved (empty, or the two passwords differ)")
    KEY_FILE.write_text(json.dumps(encrypt(key, pw)), encoding="utf-8")
    print(f"Saved {KEY_FILE}")
