# ArmBot Drawing — AI photo booth for a drawing robot

A photo booth web app: a visitor takes a photo and types their name. The booth turns the photo
into a clean black line drawing with a generative image model, then adds the name as rounded
hollow letters. A robot arm then draws it on paper with a pen, using
[ArmX](https://github.com/mohamed-m-saber/parallelogram-robot)'s picture → G-code converter.

## Features

- **Three styles**, each with its own prompt (`prompt_*.txt`):
  - **Portrait:** a faithful line portrait.
  - **Caricature:** a big head and small body, friendly exaggeration.
  - **Stencil:** bold two-tone shadows.
- **Prompts written for a pen plotter:** long continuous lines, no textures or tiny strokes, solid pupils only, so the result can be drawn by a robot.
- **Model fallback:** Gemini image models through OpenRouter, with a fallback model per style when the first one fails.
- **Name banner** ([signature.py](signature.py)): the drawing shrinks down and the name goes on top in Fredoka Bold outline letters, shaped so the robot traces each letter once.
- **Camera handling:** the booth prefers an external USB webcam over the laptop camera, by device label.
- **Protected API key:**
  - The key is encrypted at rest in `key.enc`, with PBKDF2 → SHA-256 keystream + HMAC ([secret.py](secret.py)).
  - It is unlocked once per app start with the booth password.
  - `/api/sketch` refuses requests while the booth is locked.
- **Gallery** of recent sketches. The newest one is also saved as `captures/latest_sketch.png` for the robot app.
- **Windows installer:** `install_windows.bat` sets up Python, the packages and a desktop icon.

## Tech

Python · Flask · OpenCV · Pillow · OpenRouter API (Gemini image models) · vanilla JS / HTML / CSS

## Run

```bash
pip install -r requirements.txt
python secret.py     # first time: store your OpenRouter key encrypted with a password of your choice
python app.py        # open http://127.0.0.1:5000
```

`key.enc` is not in the repository: create your own with `secret.py`.
