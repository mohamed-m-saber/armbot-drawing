const OUT_W = 900, OUT_H = 1200;

const $ = (id) => document.getElementById(id);
const video = $("video"), review = $("review");
const cd = $("countdown"), flash = $("flash"), busy = $("busy"), error = $("error");
const card = $("card"), title = $("title");
const nameForm = $("nameForm"), nameInput = $("name");
const buttons = ["begin", "retake", "continue", "draw", "again"];
const handoff = $("handoff");
const RESET_AFTER = 60000;
let resetTimer = null;

let photo = null, stream = null, style = "portrait";
const stylePick = $("stylePick");

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function show(...ids) {
  buttons.forEach((b) => ($(b).hidden = !ids.includes(b)));
}

// الخطوات اللي على اليمين: الحالية بتنوّر واللي قبلها عليها ✓
function setStep(n, finished = false) {
  document.body.dataset.step = n;
  document.querySelectorAll(".step").forEach((s) => {
    const i = Number(s.dataset.step);
    s.classList.toggle("active", i === n && !finished);
    s.classList.toggle("done", i < n || finished);
  });
}

function confetti() {
  const box = $("confetti");
  const colors = ["#7a1517", "#ed1c24", "#e0a93b", "#f8efe4"];
  for (let i = 0; i < 70; i++) {
    const p = document.createElement("i");
    p.style.left = Math.random() * 100 + "vw";
    p.style.background = colors[i % colors.length];
    p.style.animationDelay = Math.random() * 0.6 + "s";
    p.style.setProperty("--x", Math.random() * 200 - 100 + "px");
    p.style.setProperty("--r", Math.random() * 720 + "deg");
    box.appendChild(p);
  }
  setTimeout(() => box.replaceChildren(), 3600);
}

// ---------- العداد وحيطة آخر الرسومات ----------

const TILTS = ["-5deg", "3deg", "-2deg", "4deg", "-4deg", "2deg"];

function setCount(n) {
  const el = $("count");
  if (el.textContent === String(n)) return;
  el.textContent = n;
  el.classList.remove("bump");
  void el.offsetWidth;
  el.classList.add("bump");
}

function renderWall(recent, fresh) {
  const wall = $("wall");
  wall.replaceChildren();
  const emptySlot = () => {
    const slot = document.createElement("div");
    slot.className = "slot";
    slot.textContent = "Your sketch here";
    return slot;
  };
  TILTS.forEach((tilt, i) => {
    const fig = document.createElement("figure");
    fig.className = "polaroid" + (fresh && i === 0 ? " new" : "");
    fig.style.setProperty("--tilt", tilt);
    if (recent[i]) {
      const img = document.createElement("img");
      img.src = recent[i];
      img.alt = "";
      img.onerror = () => img.replaceWith(emptySlot());
      fig.appendChild(img);
    } else {
      fig.appendChild(emptySlot());
    }
    wall.appendChild(fig);
  });
}

async function loadGallery(fresh = false) {
  try {
    const g = await (await fetch("/api/gallery")).json();
    setCount(g.today);
    renderWall(g.recent, fresh);
  } catch (e) {
    renderWall([], false);
  }
}

// camera = كارت نبيتي، sketch = كارت كريمي
function setMode(mode, text) {
  card.dataset.mode = mode;
  title.textContent = text;
}

// تحت الصورة: يا العنوان يا فيلد الاسم
function showNameForm(on) {
  nameForm.hidden = !on;
  title.hidden = on;
  $("divider").hidden = on;
  kb.hidden = !on;
  document.body.classList.toggle("kb-open", on);
  if (on) updateCase();
}

// تحت الصورة: اختيار الستايل مكان العنوان
function showStylePick(on) {
  stylePick.hidden = !on;
  title.hidden = on;
  $("divider").hidden = on;
}

// تحت الرسمة: رسالة الروبوت مكان العنوان
function showHandoff(on) {
  handoff.hidden = !on;
  title.hidden = on;
  $("divider").hidden = on;
}

function setLive() {
  clearTimeout(resetTimer);
  showHandoff(false);
  showStylePick(false);
  photo = null;
  nameInput.value = "";
  showNameForm(false);
  review.hidden = true;
  error.textContent = "";
  setMode("camera", "Get ready to be sketched!");
  setStep(1);
  show("begin");
  startCamera();
}

// الكاميرا بتفضل شغالة لحد ما الصورة تتاخد، وبتتقفل لحد New photo / Retake
// External camera first (USB webcam, DroidCam phone); the laptop's built-in camera only if
// there is no other one, or the other one does not work.
const BUILT_IN_CAM = /integrated|built-?in|facetime|internal|truevision|easycamera/i;
const PREFERRED_CAM = /fantech|luminous/i;
const CAM_SIZE = { width: { ideal: 1920 }, height: { ideal: 1080 } };

async function externalCamera() {
  const cams = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "videoinput");
  return cams.find((c) => PREFERRED_CAM.test(c.label))                  // the booth's Fantech webcam
    || cams.find((c) => c.label && !BUILT_IN_CAM.test(c.label)) || null;
}

async function startCamera() {
  if (stream) return;
  const md = navigator.mediaDevices;
  try {
    let cams = (await md.enumerateDevices()).filter((d) => d.kind === "videoinput");
    if (cams.length && !cams.some((c) => c.label)) {
      // camera names are only shown after the camera was allowed once: ask, then look again
      (await md.getUserMedia({ video: true, audio: false })).getTracks().forEach((t) => t.stop());
    }
    const cam = await externalCamera();
    if (cam) {
      try {
        stream = await md.getUserMedia({ video: { deviceId: { exact: cam.deviceId }, ...CAM_SIZE }, audio: false });
      } catch (e) {
        stream = null;                                   // external camera not working: built-in one
      }
    }
    if (!stream) {
      stream = await md.getUserMedia({ video: { facingMode: "user", ...CAM_SIZE }, audio: false });
    }
    video.srcObject = stream;
  } catch (e) {
    error.textContent = "Camera not available: " + e.message;
  }
}

function stopCamera() {
  if (!stream) return;
  stream.getTracks().forEach((t) => t.stop());
  stream = null;
  video.srcObject = null;
}

// ---------- كيبورد الشاشة ----------

const kb = $("kb");
const KB_ROWS = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"];
const MAX_NAME = 16;

function buildKeyboard() {
  const rows = KB_ROWS.map((r) => [...r].map((k) => ({ k, label: k, cls: "letter" })));
  rows[2].push({ k: "back", label: "⌫", cls: "wide" });
  rows.push([
    { k: "-", label: "-", cls: "" },
    { k: " ", label: "space", cls: "space" },
    { k: "'", label: "'", cls: "" },
  ]);
  for (const row of rows) {
    const div = document.createElement("div");
    div.className = "kb-row";
    for (const { k, label, cls } of row) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "key " + cls;
      b.textContent = label;
      b.addEventListener("pointerdown", (e) => {
        e.preventDefault(); // مايسرقش الفوكس من الفيلد
        typeKey(k);
      });
      div.appendChild(b);
    }
    kb.appendChild(div);
  }
}

// أول حرف في كل كلمة كابيتال، والباقي سمول
function capNext() {
  const v = nameInput.value;
  return v === "" || / $|-$/.test(v);
}

function updateCase() {
  kb.classList.toggle("lower", !capNext());
}

function typeKey(k) {
  let v = nameInput.value;
  if (k === "back") v = v.slice(0, -1);
  else if (v.length < MAX_NAME) {
    if (k === " " && capNext()) return; // مفيش مسافة في الأول أو مسافتين ورا بعض
    v += capNext() ? k.toUpperCase() : k.toLowerCase();
  }
  nameInput.value = v;
  updateCase();
}

nameInput.addEventListener("input", updateCase);
buildKeyboard();

async function countdown() {
  title.textContent = "Say cheese!";
  for (const n of [3, 2, 1]) {
    cd.textContent = n;
    cd.classList.remove("pop");
    void cd.offsetWidth; // يعيد تشغيل الأنيميشن
    cd.classList.add("pop");
    await sleep(1000);
  }
  cd.textContent = "";
  cd.classList.remove("pop");
}

// ياخد فريم بنفس القص اللي ظاهر على الشاشة، معكوس زي المراية
function grabFrame() {
  const vw = video.videoWidth, vh = video.videoHeight;
  const target = OUT_W / OUT_H;
  let sw = vw, sh = vh;
  if (vw / vh > target) sw = vh * target;
  else sh = vw / target;
  const sx = (vw - sw) / 2, sy = (vh - sh) / 2;

  const c = document.createElement("canvas");
  c.width = OUT_W;
  c.height = OUT_H;
  const ctx = c.getContext("2d");

  ctx.save();
  ctx.translate(OUT_W, 0);
  ctx.scale(-1, 1);
  ctx.drawImage(video, sx, sy, sw, sh, 0, 0, OUT_W, OUT_H);
  ctx.restore();

  return c.toDataURL("image/jpeg", 0.92);
}

$("begin").onclick = async () => {
  if (!video.videoWidth) {
    error.textContent = "Camera is not ready yet.";
    return;
  }
  show();
  await countdown();
  flash.classList.remove("on");
  void flash.offsetWidth;
  flash.classList.add("on");
  photo = grabFrame();
  stopCamera();
  review.src = photo;
  review.hidden = false;
  title.textContent = "Looking good?";
  show("retake", "continue");
};

$("retake").onclick = setLive;
$("again").onclick = setLive;

$("continue").onclick = () => {
  setStep(2);
  showStylePick(true);
  show("retake");
};

stylePick.querySelectorAll(".style-opt").forEach((opt) => {
  opt.onclick = () => {
    style = opt.dataset.style;
    showStylePick(false);
    setStep(3);
    showNameForm(true);
    show("retake", "draw");
    nameInput.focus();
  };
});

// كيبورد الجهاز العادي: حروف إنجليزي بس عشان الخط يكتبها
nameInput.addEventListener("input", () => {
  const clean = nameInput.value.replace(/[^A-Za-z '\-]/g, "").slice(0, MAX_NAME);
  if (clean !== nameInput.value) nameInput.value = clean;
});

nameForm.onsubmit = (e) => {
  e.preventDefault();
  $("draw").click();
};

$("draw").onclick = async () => {
  const name = nameInput.value.trim();
  if (!name) {
    nameInput.classList.remove("shake");
    void nameInput.offsetWidth;
    nameInput.classList.add("shake");
    nameInput.focus();
    return;
  }
  showNameForm(false);
  setStep(4);
  show();
  busy.hidden = false;
  title.textContent = "Sketching you…";
  try {
    const res = await fetch("/api/sketch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image: photo, name, style }),
    });
    if (!res.ok) throw new Error("server error " + res.status);
    const { url } = await res.json();
    review.src = url;
    setMode("sketch", `Here's your sketch, ${name}!`);
    setStep(4, true);
    confetti();
    loadGallery(true);
    // الرسمة فاضلة باينة عشان الشخص يصوّرها، ونرجع للكاميرا لوحدنا بعد دقيقة
    showHandoff(true);
    show("again");
    resetTimer = setTimeout(setLive, RESET_AFTER);
  } catch (e) {
    error.textContent = "Sketch failed: " + e.message;
    setStep(3);
    showNameForm(true);
    show("retake", "draw");
  } finally {
    busy.hidden = true;
  }
};

// اللوجو inline عشان ياخد لون الكارت (نبيتي أو كريمي)
fetch("img/roboxLogo-red.svg")
  .then((r) => r.text())
  .then((svg) => {
    $("logo").innerHTML = svg.replace(/fill="#(ED1C24|ffffff)"/gi, 'fill="currentColor"');
  });

// كلمة السر: مرة واحدة لما البرنامج يفتح؛ السيرفر بيفتكرها لحد ما يتقفل (الـ reload مش بيسأل تاني)
async function checkLock() {
  try {
    if (!(await (await fetch("/api/locked")).json()).locked) return;
  } catch (e) {
    return;
  }
  const lock = $("lock"), pw = $("lockPw"), err = $("lockErr");
  lock.hidden = false;
  pw.focus();
  $("lockForm").onsubmit = async (e) => {
    e.preventDefault();
    err.textContent = "";
    let res = null;
    try {
      res = await fetch("/api/unlock", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password: pw.value }),
      });
    } catch (e2) {
      err.textContent = "The app is not running";
      return;
    }
    if (res.ok) {
      lock.hidden = true;
      pw.value = "";
    } else {
      err.textContent = "Wrong password";
      pw.value = "";
      pw.focus();
    }
  };
}

loadGallery();
setLive();
checkLock();
