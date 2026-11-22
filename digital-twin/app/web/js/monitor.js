// =========================================================================
//  Jendela Serial monitor (spec 004): semua baris laptop <-> ESP32 secara langsung,
//  dan kirim perintah manual (hanya saat robot Siaga atau Dihentikan).
//  Logika murni ada di monitor_model.js (punya tes).
// =========================================================================
import {
  appendLines, canSend, dirLabel, formatTime, lineKind, sendHint, validateLine, visibleLines,
} from "./monitor_model.js";

const $ = (id) => document.getElementById(id);
const logBox = $("monLog");
const listEl = $("monLines");

let lines = [];
let paused = false;
let state = "IDLE";
let rendered = 0;          // jumlah baris (setelah filter) yang sudah ada di DOM

function rowFor(entry) {
  const li = document.createElement("li");
  li.className = `k-${lineKind(entry)}`;
  const time = document.createElement("span");
  time.className = "time";
  time.textContent = formatTime(entry.t);
  const dir = document.createElement("span");
  dir.className = "dir";
  dir.textContent = dirLabel(entry.dir);
  const text = document.createElement("span");
  text.className = "text";
  text.textContent = entry.text;
  li.append(time, dir, text);
  return li;
}

/** full = gambar ulang semua (setelah filter berubah, dibersihkan, atau baris lama terpotong). */
function render(full = false) {
  const view = visibleLines(lines, { hideStatus: $("hideStatus").checked });
  if (full) {
    listEl.replaceChildren(...view.map(rowFor));
  } else {
    const frag = document.createDocumentFragment();
    for (const e of view.slice(rendered)) frag.append(rowFor(e));
    listEl.append(frag);
  }
  rendered = view.length;
  $("monEmpty").hidden = rendered > 0;
  if (!paused) logBox.scrollTop = logBox.scrollHeight;
}

function applyState(s) {
  state = s;
  document.body.dataset.state = s;
  const ok = canSend(s);
  $("sendInput").disabled = !ok;
  $("sendBtn").disabled = !ok;
  const hint = $("sendHint");
  hint.classList.remove("err");
  hint.textContent = sendHint(s);
}

function connect() {
  const es = new EventSource("serial");
  es.onopen = () => {
    $("monConn").textContent = "Tersambung ke aplikasi";
    $("monConn").classList.remove("bad");
  };
  es.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    const headBefore = lines.length ? lines[0].seq : null;
    lines = appendLines(lines, msg.lines);
    const trimmed = headBefore !== null && lines.length > 0 && lines[0].seq !== headBefore;
    render(trimmed);
    if (msg.state !== state) applyState(msg.state);
  };
  es.onerror = () => {
    $("monConn").textContent = "Aplikasi tidak terhubung, mencoba lagi…";
    $("monConn").classList.add("bad");
  };
}

$("pauseBtn").addEventListener("click", (e) => {
  paused = !paused;
  e.currentTarget.setAttribute("aria-pressed", String(paused));
  e.currentTarget.textContent = paused ? "Lanjut gulir" : "Jeda gulir";
  if (!paused) logBox.scrollTop = logBox.scrollHeight;
});
$("clearBtn").addEventListener("click", () => { lines = []; render(true); });
$("hideStatus").addEventListener("change", () => render(true));

$("sendForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const hint = $("sendHint");
  const v = validateLine($("sendInput").value);
  if (!v.ok) {
    hint.textContent = v.error;
    hint.classList.add("err");
    return;
  }
  if (!canSend(state)) return;
  try {
    const r = await fetch("api/cmd", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cmd: "serial", line: v.line }),
    });
    if (!r.ok) throw new Error();
    $("sendInput").value = "";
    applyState(state);
  } catch {
    hint.textContent = "Gagal mengirim ke aplikasi.";
    hint.classList.add("err");
  }
});

applyState("IDLE");
render(true);
connect();
