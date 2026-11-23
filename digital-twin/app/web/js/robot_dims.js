// =========================================================================
//  Ukuran servo dan tata letak bagian statis model 3D (spec 002, dua servo lengan: spec 005).
//  Modul murni tanpa import three, supaya bisa dites dengan `node --test`.
//  Satuan cm. Koordinat three: x maju, y atas, z samping (sama dengan twin.js).
// =========================================================================

/** Ukuran bodi servo (cm). height = searah poros output. */
export const SERVO = Object.freeze({
  MG996R: Object.freeze({ length: 4.07, width: 1.97, height: 4.29 }),   // spesifikasi toko
  SG90: Object.freeze({ length: 2.22, width: 1.18, height: 3.1 }),
});

// Konstanta bentuk model (bukan ukuran fisik yang dikalibrasi)
const PLATE_H = 0.8;             // tebal pelat dasar
const COLUMN_CLEAR = 0.4;        // celah vertikal di atas servo base di dalam tiang
const COLUMN_MARGIN = 0.25;      // jarak radial dari sudut servo base ke dinding tiang
const PLATE_EXTRA = 1.9;         // pelat lebih lebar dari tiang
const TURRET_H = 0.6;
const CLEAR = 0.3;               // celah minimum antar bagian
const SHAFT_FROM_END = 1.0;      // jarak poros output MG996R dari ujung bodi
const ARM_PLATE_T = 0.3;         // tebal pelat lengan
const ARM_PLATE_H = 1.5;         // tinggi pelat lengan
const BRACKET_T = 0.34;
const BRACKET_LEN = 2.4;
const BRACKET_ABOVE_AXLE = 1.0;
const GAP = 0.1;                 // celah antar lapisan di sumbu z

const D2R = Math.PI / 180;
const S = SERVO.MG996R;

/** Bagian bawah pedestal sampai atas turret (tidak bergantung pada L/H0). */
function stack() {
  const columnHeight = S.height + COLUMN_CLEAR;
  const columnRadius = Math.hypot(S.length / 2, S.width / 2) + COLUMN_MARGIN;
  const columnTop = PLATE_H + columnHeight;
  const turretTop = columnTop + TURRET_H;
  return { columnHeight, columnRadius, columnTop, turretTop };
}

/** Seberapa jauh pelat lengan turun di bawah poros, tepat di tepi turret, pada pitch terendah. */
function armDropAtTurret(columnRadius, pitchMin) {
  const p = Math.min(pitchMin, 0) * D2R;
  return columnRadius * Math.sin(-p) + (ARM_PLATE_H / 2) * Math.cos(p);
}

/** H0 minimum agar servo lengan dan lengan (di pitch terendah) tidak menyentuh turret. */
export function minH0(pitchMin = -30) {
  const { columnRadius, turretTop } = stack();
  return turretTop + CLEAR + Math.max(S.width / 2, armDropAtTurret(columnRadius, pitchMin));
}

const box = (cx, cy, cz, sx, sy, sz) => ({ center: { x: cx, y: cy, z: cz }, size: { x: sx, y: sy, z: sz } });

/**
 * Tata letak bagian statis robot untuk L/H0 tertentu (pose yaw = 0, pitch = 0).
 * Melempar Error kalau H0 terlalu kecil untuk servo MG996R.
 */
export function layout(L, H0, pitchMin = -30) {
  if (!(L > 0)) throw new Error(`L harus > 0 (dapat ${L})`);
  const need = minH0(pitchMin);
  if (H0 < need - 1e-9) {
    throw new Error(`H0 ${H0} cm terlalu kecil untuk MG996R; minimal ${need.toFixed(2)} cm`);
  }
  const { columnHeight, columnRadius, columnTop, turretTop } = stack();
  const plateRadius = columnRadius + PLATE_EXTRA;

  // Dua servo lengan menyamping dan berhadapan (spec 005): poros output searah z, tepat di (x 0, y H0),
  // menghadap ke dalam. Dari tengah ke luar: pelat lengan, servo lengan, bracket.
  // Jarak pelat lengan tetap seperti versi satu servo, supaya lebar lengan tidak berubah.
  const servoHalfZ = S.height / 2;
  const armPlateZ = servoHalfZ + GAP + ARM_PLATE_T / 2;
  const armServoZ = armPlateZ + ARM_PLATE_T / 2 + GAP + servoHalfZ;
  const bracketZ = armServoZ + servoHalfZ + GAP + BRACKET_T / 2;
  const bracketTop = H0 + BRACKET_ABOVE_AXLE;
  const bracketH = bracketTop - turretTop;
  const armServoCx = -(S.length / 2 - SHAFT_FROM_END);

  const boxes = {
    plate: box(0, PLATE_H / 2, 0, 2 * plateRadius, PLATE_H, 2 * plateRadius),
    column: box(0, PLATE_H + columnHeight / 2, 0, 2 * columnRadius, columnHeight, 2 * columnRadius),
    baseServo: box(0, PLATE_H + COLUMN_CLEAR / 2 + S.height / 2, 0, S.length, S.height, S.width),
    turret: box(0, columnTop + TURRET_H / 2, 0, 2 * columnRadius, TURRET_H, 2 * columnRadius),
    bracketL: box(0, turretTop + bracketH / 2, bracketZ, BRACKET_LEN, bracketH, BRACKET_T),
    bracketR: box(0, turretTop + bracketH / 2, -bracketZ, BRACKET_LEN, bracketH, BRACKET_T),
    armServoL: box(armServoCx, H0, armServoZ, S.length, S.width, S.height),    // GPIO 14, kiri dari depan
    armServoR: box(armServoCx, H0, -armServoZ, S.length, S.width, S.height),   // GPIO 26, kanan dari depan
    armPlateL: box(L / 2, H0, armPlateZ, L, ARM_PLATE_H, ARM_PLATE_T),
    armPlateR: box(L / 2, H0, -armPlateZ, L, ARM_PLATE_H, ARM_PLATE_T),
  };

  const p = Math.min(pitchMin, 0) * D2R;
  return {
    boxes,
    plateHeight: PLATE_H,
    plateRadius,
    columnHeight,
    columnRadius,
    columnTop,
    turretTop,
    turretHeight: TURRET_H,
    axleY: H0,
    axleLength: 2 * (bracketZ + BRACKET_T),
    armServoCx,
    armServoZ,
    armPlateZ,
    armPlateThickness: ARM_PLATE_T,
    armPlateHeight: ARM_PLATE_H,
    bracketZ,
    bracketThickness: BRACKET_T,
    bracketLength: BRACKET_LEN,
    bracketTop,
    bracketHeight: bracketH,
    // titik terendah pelat lengan tepat di tepi turret saat pitch terendah
    armLowestOverTurret: H0 + columnRadius * Math.sin(p) - (ARM_PLATE_H / 2) * Math.cos(p),
  };
}
