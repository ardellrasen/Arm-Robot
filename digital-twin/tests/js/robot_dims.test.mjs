// Tes ukuran dan tata letak model 3D (spec 002). Jalankan: node --test tests/js
import { test } from "node:test";
import assert from "node:assert/strict";
import { SERVO, layout, minH0 } from "../../app/web/js/robot_dims.js";

const L = 15, H0 = 10, PITCH_MIN = -30;   // nilai default config.yaml
const EPS = 1e-9;

/** Rentang [min, max] sebuah kotak {center, size} pada sumbu k. */
const span = (b, k) => [b.center[k] - b.size[k] / 2, b.center[k] + b.size[k] / 2];

/** Dua kotak saling menembus (bersentuhan di permukaan tidak dihitung). */
function overlaps(a, b) {
  return ["x", "y", "z"].every((k) => {
    const [a0, a1] = span(a, k), [b0, b1] = span(b, k);
    return a0 < b1 - EPS && b0 < a1 - EPS;
  });
}

/** Kotak a berada sepenuhnya di dalam kotak b. */
function inside(a, b) {
  return ["x", "y", "z"].every((k) => {
    const [a0, a1] = span(a, k), [b0, b1] = span(b, k);
    return a0 >= b0 - EPS && a1 <= b1 + EPS;
  });
}

test("ukuran MG996R sesuai spesifikasi toko (40,7 × 19,7 × 42,9 mm)", () => {
  assert.deepEqual(SERVO.MG996R, { length: 4.07, width: 1.97, height: 4.29 });
});

test("ukuran SG90 tercatat (22,2 × 11,8 × 31 mm)", () => {
  assert.deepEqual(SERVO.SG90, { length: 2.22, width: 1.18, height: 3.1 });
});

test("servo base MG996R muat di dalam tiang pedestal", () => {
  const lay = layout(L, H0, PITCH_MIN);
  assert.ok(inside(lay.boxes.baseServo, lay.boxes.column));
  assert.ok(lay.columnHeight > SERVO.MG996R.height);
});

test("servo lengan MG996R muat di antara bracket dan pelat lengan", () => {
  const lay = layout(L, H0, PITCH_MIN);
  const [s0, s1] = span(lay.boxes.armServo, "z");
  assert.ok(s1 <= lay.armPlateZ - lay.armPlateThickness / 2);
  assert.ok(lay.armPlateZ + lay.armPlateThickness / 2 <= lay.bracketZ - lay.bracketThickness / 2);
  assert.equal(s0, -s1);
});

test("poros lengan berada di tinggi H0 dan di x = 0", () => {
  const lay = layout(L, H0, PITCH_MIN);
  assert.equal(lay.axleY, H0);
  const [x0, x1] = span(lay.boxes.armServo, "x");
  assert.ok(x0 < 0 && x1 > 0, "poros servo lengan harus berada di dalam bodi servo");
  assert.equal(lay.boxes.armServo.center.y, H0);
});

test("tidak ada bagian yang saling menembus pada L 15 / H0 10", () => {
  const { boxes } = layout(L, H0, PITCH_MIN);
  // servo base memang di dalam tiang (diuji terpisah)
  const skip = new Set(["baseServo|column", "column|baseServo"]);
  const names = Object.keys(boxes);
  for (let i = 0; i < names.length; i++) {
    for (let j = i + 1; j < names.length; j++) {
      const key = `${names[i]}|${names[j]}`;
      if (skip.has(key)) continue;
      assert.ok(!overlaps(boxes[names[i]], boxes[names[j]]), `${names[i]} menembus ${names[j]}`);
    }
  }
});

test("lengan di pitch terendah tidak menyentuh turret", () => {
  const lay = layout(L, H0, PITCH_MIN);
  assert.ok(lay.armLowestOverTurret > lay.turretTop);
});

test("H0 yang terlalu kecil untuk MG996R ditolak dengan pesan jelas", () => {
  const h = minH0(PITCH_MIN);
  assert.ok(h > 6 && h < H0, `H0 minimum ${h} harus di antara 6 (MG90S lama) dan 10`);
  assert.throws(() => layout(L, h - 0.5, PITCH_MIN), /H0/);
  assert.doesNotThrow(() => layout(L, h, PITCH_MIN));
});
