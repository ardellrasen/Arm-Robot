// Teks posisi servo dari laporan firmware (spec 005). Logika murni tanpa three, dites dengan node --test.

/** actual: {base, lengan, grip, lengan2?} derajat. lengan2 = servo lengan kanan (null kalau tidak dilaporkan). */
export function fwStateText(actual) {
  const r = (v) => Math.round(v);
  const text = `servo ${r(actual.base)}, ${r(actual.lengan)}, ${r(actual.grip)}`;
  return actual.lengan2 == null ? text : `${text}, kanan ${r(actual.lengan2)}`;
}
