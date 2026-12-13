#!/usr/bin/env python3
"""Packs the files another (Windows) computer needs into ArmBot_Drawing_Windows.zip.
No captures (people's photos), backups or old prompt copies."""
import os, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["README.txt", "install_windows.bat", "install.py", "requirements.txt", "armbot.ico",
         "app.py", "stylize.py", "signature.py", "secret.py", "key.enc",
         "prompt_portrait.txt", "prompt_caricature.txt", "prompt_stencil.txt"]
FOLDERS = ["static", "fonts"]
UNUSED = {"roboxLogo-white.svg"}                       # the page only uses the red logo

names = list(FILES)
for d in FOLDERS:
    for root, _, files in os.walk(os.path.join(HERE, d)):
        names += [os.path.relpath(os.path.join(root, f), HERE) for f in sorted(files)
                  if f not in UNUSED]
out = os.path.join(HERE, "ArmBot_Drawing_Windows.zip")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for name in names:
        z.write(os.path.join(HERE, name), "ArmBot_Drawing/" + name.replace(os.sep, "/"))
print(f"{out}: {len(names)} files, {os.path.getsize(out) / 1e3:.0f} kB")
