// Tes logika jendela Serial monitor (spec 004). Jalankan: node --test "tests/js/*.test.mjs"
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  MAX_LINES, appendLines, canSend, lineKind, sendHint, validateLine, visibleLines, formatTime, dirLabel,
} from "../../app/web/js/monitor_model.js";

const L = (seq, dir, text) => ({ seq, t: 0, dir, text });

test("jenis baris menentukan warna/label", () => {
  assert.equal(lineKind(L(1, "tx", "A 100 90 0")), "tx");
  assert.equal(lineKind(L(2, "rx", "T 93 90 20 | 120 90 20 | AKTIF")), "status");
  assert.equal(lineKind(L(3, "rx", "INFO terhubung")), "info");
  assert.equal(lineKind(L(4, "rx", "ERR perintah tidak dikenal")), "err");
  assert.equal(lineKind(L(5, "rx", "OK")), "rx");
  assert.equal(lineKind(L(6, "sys", "ditolak: robot sedang aktif")), "sys");
});

test("label arah dalam sentence case", () => {
  assert.equal(dirLabel("tx"), "Laptop → ESP32");
  assert.equal(dirLabel("rx"), "ESP32 → laptop");
  assert.equal(dirLabel("sys"), "Aplikasi");
});

test("baris baru ditambahkan, duplikat dibuang, dibatasi MAX_LINES", () => {
  let list = appendLines([], [L(1, "rx", "READY"), L(2, "rx", "OK")]);
  list = appendLines(list, [L(2, "rx", "OK"), L(3, "tx", "P")]);       // seq 2 sudah ada
  assert.deepEqual(list.map((x) => x.seq), [1, 2, 3]);
  const many = Array.from({ length: MAX_LINES + 50 }, (_, i) => L(10 + i, "rx", "T"));
  const capped = appendLines(list, many);
  assert.equal(capped.length, MAX_LINES);
  assert.equal(capped.at(-1).seq, 10 + MAX_LINES + 49);
});

test("filter laporan status", () => {
  const list = [L(1, "rx", "T 90 90 20 | 90 90 20 | PULANG"), L(2, "rx", "INFO terhubung"), L(3, "tx", "P")];
  assert.equal(visibleLines(list, { hideStatus: false }).length, 3);
  assert.deepEqual(visibleLines(list, { hideStatus: true }).map((x) => x.seq), [2, 3]);
});

test("kirim manual hanya saat Siaga atau Dihentikan", () => {
  assert.equal(canSend("IDLE"), true);
  assert.equal(canSend("ESTOP"), true);
  assert.equal(canSend("LIVE"), false);
  assert.equal(canSend(undefined), false);
  assert.match(sendHint("LIVE"), /aktif/i);
  assert.match(sendHint("ESTOP"), /keep-alive|ditimpa/i);
  assert.equal(sendHint("IDLE"), "");
});

test("validasi baris perintah", () => {
  assert.deepEqual(validateLine("  P "), { ok: true, line: "P" });
  assert.equal(validateLine("").ok, false);
  assert.equal(validateLine("A " + "9".repeat(70)).ok, false);
  assert.equal(validateLine("A 9é 9 0").ok, false);
});

test("format waktu jam:menit:detik.milidetik", () => {
  const t = new Date(2026, 10, 22, 9, 5, 7, 42).getTime() / 1000;
  assert.equal(formatTime(t), "09.05.07,042");
});
