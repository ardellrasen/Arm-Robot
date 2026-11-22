// Tes teks UI per mode (spec 003: mode SIL). Jalankan: node --test "tests/js/*.test.mjs"
import { test } from "node:test";
import assert from "node:assert/strict";
import { modeText } from "../../app/web/js/mode_text.js";

test("setiap mode punya semua teks UI", () => {
  for (const mode of ["SIMULASI", "ASLI", "SIL"]) {
    const t = modeText(mode);
    for (const key of ["chip", "link", "follow", "offline"]) {
      assert.equal(typeof t[key], "string", `${mode}.${key}`);
      assert.ok(t[key].length > 0);
    }
  }
});

test("mode SIL menyebut firmware asli, bukan simulasi atau kabel virtual", () => {
  const t = modeText("SIL");
  assert.match(t.chip, /SIL/);
  assert.match(t.follow, /firmware asli/);
  assert.doesNotMatch(t.offline, /Tekan U/);
});

test("teks mode lama tidak berubah", () => {
  assert.equal(modeText("ASLI").chip, "Robot asli");
  assert.equal(modeText("SIMULASI").chip, "Simulasi");
  assert.equal(modeText("ASLI").offline, "Robot belum tersambung. Periksa kabel USB ke ESP32.");
  assert.equal(modeText("SIMULASI").offline, "Kabel virtual dicabut. Tekan U untuk menyambung lagi.");
});

test("mode tak dikenal memakai teks simulasi", () => {
  assert.deepEqual(modeText("APA"), modeText("SIMULASI"));
});
