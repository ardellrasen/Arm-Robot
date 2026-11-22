// =========================================================================
//  Logika murni jendela Serial monitor (spec 004). Dites dengan node --test.
//  Baris dari server: {seq, t (detik epoch), dir: "tx"|"rx"|"sys", text}
// =========================================================================
export const MAX_LINES = 2000;   // baris yang disimpan di jendela
export const LINE_MAX = 63;      // sama dengan batas baris firmware

const DIR_LABEL = { tx: "Laptop → ESP32", rx: "ESP32 → laptop", sys: "Aplikasi" };

export function dirLabel(dir) {
  return DIR_LABEL[dir] ?? dir;
}

/** Jenis baris untuk tampilan: tx, rx, status (laporan T), info, err, sys. */
export function lineKind(entry) {
  if (entry.dir === "tx" || entry.dir === "sys") return entry.dir;
  const t = entry.text ?? "";
  if (t.startsWith("T ")) return "status";
  if (t.startsWith("INFO ")) return "info";
  if (t.startsWith("ERR")) return "err";
  return "rx";
}

/** Tambah baris baru (urut seq), buang yang sudah ada, simpan paling banyak `max`. */
export function appendLines(list, incoming, max = MAX_LINES) {
  const lastSeq = list.length ? list[list.length - 1].seq : 0;
  const fresh = incoming.filter((x) => x.seq > lastSeq);
  const out = list.concat(fresh);
  return out.length > max ? out.slice(out.length - max) : out;
}

export function visibleLines(list, { hideStatus = false } = {}) {
  return hideStatus ? list.filter((x) => lineKind(x) !== "status") : list;
}

export function canSend(state) {
  return state === "IDLE" || state === "ESTOP";
}

/** Penjelasan singkat di bawah kotak isian, sesuai status robot. */
export function sendHint(state) {
  if (state === "LIVE") return "Robot sedang aktif mengikuti tangan. Perintah manual bisa dikirim saat Siaga atau Dihentikan.";
  if (state === "ESTOP") return "Robot dihentikan: perintah gerak (A) langsung ditimpa keep-alive aplikasi. Coba gerak manual saat Siaga.";
  return "";
}

export function validateLine(text) {
  const line = (text ?? "").trim();
  if (!line) return { ok: false, error: "Baris kosong." };
  if (line.length > LINE_MAX) return { ok: false, error: `Maksimal ${LINE_MAX} karakter.` };
  if (!/^[\x20-\x7e]+$/.test(line)) return { ok: false, error: "Hanya huruf, angka, dan tanda baca biasa (ASCII)." };
  return { ok: true, line };
}

const pad = (n, w = 2) => String(n).padStart(w, "0");

/** Waktu lokal "JJ.MM.DD,mmm" (format Indonesia). */
export function formatTime(epochSeconds) {
  const d = new Date(epochSeconds * 1000);
  return `${pad(d.getHours())}.${pad(d.getMinutes())}.${pad(d.getSeconds())},${pad(d.getMilliseconds(), 3)}`;
}
