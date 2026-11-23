// Tes teks posisi servo dari laporan firmware (spec 005). Jalankan: node --test "tests/js/*.test.mjs"
import { test } from "node:test";
import assert from "node:assert/strict";
import { fwStateText } from "../../app/web/js/fw_text.js";

test("4 servo: lengan kanan ikut ditampilkan", () => {
  assert.equal(fwStateText({ base: 90, lengan: 60, grip: 20, lengan2: 125 }), "servo 90, 60, 20, kanan 125");
});

test("tanpa laporan servo kanan (firmware lama)", () => {
  assert.equal(fwStateText({ base: 90, lengan: 60, grip: 20, lengan2: null }), "servo 90, 60, 20");
  assert.equal(fwStateText({ base: 90, lengan: 60, grip: 20 }), "servo 90, 60, 20");
});

test("dibulatkan", () => {
  assert.equal(fwStateText({ base: 89.6, lengan: 60.4, grip: 20.5, lengan2: 119.5 }), "servo 90, 60, 21, kanan 120");
});
