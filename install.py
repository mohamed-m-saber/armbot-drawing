#!/usr/bin/env python3
"""
Installs the ArmBot Drawing app (photo booth) on this Windows computer. Started by
install_windows.bat (it first makes sure Python is there). Each step is skipped when it is
already done, so it is safe to run again (for example after moving the folder):
  1. a private Python environment in .venv (the computer's own Python is not changed)
  2. the packages from requirements.txt, only if one is missing
  3. the "ArmBot Drawing" icon on the desktop
"""
import os, sys, subprocess, venv

HERE = os.path.dirname(os.path.abspath(__file__))
VENV = os.path.join(HERE, ".venv")
PY = os.path.join(VENV, "Scripts", "python.exe") if os.name == "nt" else os.path.join(VENV, "bin", "python")
MODULES = "flask, cv2, numpy, PIL"                     # what requirements.txt installs
NAME = "ArmBot Drawing"
ENV = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}


def step(text):
    print(f"\n-- {text}", flush=True)


def ok(text):
    print(f"   OK {text}", flush=True)


def fail(text):
    print(f"\n   FAILED: {text}\n", flush=True)
    sys.exit(1)


if sys.version_info < (3, 10):
    fail(f"Python 3.10 or newer is needed (this is {sys.version.split()[0]})")
print(f"{NAME} installer - folder {HERE}, Python {sys.version.split()[0]}")

step("Python environment (.venv)")
if os.path.exists(PY) and subprocess.run([PY, "-c", "pass"], env=ENV).returncode == 0:
    ok("already there")
else:
    venv.EnvBuilder(with_pip=True, clear=True).create(VENV)
    ok("made")

step("Packages")
if subprocess.run([PY, "-c", f"import {MODULES}"], capture_output=True, env=ENV).returncode == 0:
    ok("all already installed")
else:
    print("   installing (needs the internet, a few minutes the first time)...", flush=True)
    r = subprocess.run([PY, "-m", "pip", "install", "--disable-pip-version-check", "-q",
                        "-r", os.path.join(HERE, "requirements.txt")], env=ENV)
    if r.returncode or subprocess.run([PY, "-c", f"import {MODULES}"], env=ENV).returncode:
        fail("Installing the packages failed - check the internet connection and run the installer again")
    ok("installed")

if os.name == "nt":
    step("Desktop icon")
    q = lambda v: "'" + v.replace("'", "''") + "'"                     # PowerShell string
    ps = (f"$p = Join-Path ([Environment]::GetFolderPath('Desktop')) {q(NAME + '.lnk')}\n"
          "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($p)\n"
          f"$s.TargetPath = {q(PY)}\n$s.Arguments = {q(chr(34) + os.path.join(HERE, 'app.py') + chr(34))}\n"
          f"$s.WorkingDirectory = {q(HERE)}\n$s.IconLocation = {q(os.path.join(HERE, 'armbot.ico'))}\n"
          "$s.WindowStyle = 7\n"                                         # its black window starts minimized
          "$s.Description = 'ArmBot Drawing - photo booth for the drawing robot'\n$s.Save()\nWrite-Output $p\n")
    script = os.path.join(HERE, "make_shortcut.ps1")
    with open(script, "w", encoding="utf-8-sig") as f:
        f.write(ps)
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script],
                             capture_output=True, text=True)
    finally:
        os.remove(script)
    if out.returncode or not out.stdout.strip():
        fail("Could not make the desktop icon:\n" + out.stderr)
    ok(out.stdout.strip())

print(f"\nDone. Start it with the {NAME} icon on the desktop.")
