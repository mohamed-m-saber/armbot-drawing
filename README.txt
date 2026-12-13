ARMBOT DRAWING (photo booth) - installation on Windows
=====================================================

1. Unzip this folder where it should stay (e.g. Documents). If you move it later, run the installer again.
2. Double-click  install_windows.bat  (it needs the internet the first time).
   It installs Python if needed and the packages, and puts an "ArmBot Drawing" icon on the desktop.
   Anything already installed is skipped, so running it again is safe.
3. Plug in the USB webcam (Fantech C30). The app uses it by itself; without it, the laptop camera.
4. Click the ArmBot Drawing icon. The booth opens in the browser (http://127.0.0.1:5000).
   Type the app password once (it is asked each time the app is opened, not for every photo).
   Allow the camera when the browser asks. A small black window opens minimized in the taskbar:
   that is the app - closing it stops the app.

The sketches need the internet: the photo is turned into a drawing by the AI (Gemini, through OpenRouter).
Photos and sketches are saved in the "captures" folder; the newest sketch is also captures\latest_sketch.png,
ready for the ArmX app (G-code page -> Picture -> G-code).

The AI key is kept encrypted in key.enc and only works with the app password. To use another key
or another password: python secret.py  (in this folder)
