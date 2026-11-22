// =========================================================================
//  Teks UI per mode link (spec 003). Modul murni: dites dengan node --test.
//  SIMULASI = VirtualESP32 (Python), ASLI = ESP32 via USB, SIL = firmware asli di laptop.
// =========================================================================
export const MODE_TEXT = Object.freeze({
  SIMULASI: Object.freeze({
    chip: "Simulasi",
    link: "Virtual",
    follow: "Model mengikuti robot virtual",
    offline: "Kabel virtual dicabut. Tekan U untuk menyambung lagi.",
  }),
  ASLI: Object.freeze({
    chip: "Robot asli",
    link: "Tersambung",
    follow: "Model mengikuti robot fisik",
    offline: "Robot belum tersambung. Periksa kabel USB ke ESP32.",
  }),
  SIL: Object.freeze({
    chip: "Firmware asli (SIL)",
    link: "Firmware SIL",
    follow: "Model mengikuti firmware asli di laptop",
    offline: "Program firmware (SIL) berhenti. Lihat terminal.",
  }),
});

/** Teks UI untuk mode tertentu; mode tak dikenal memakai teks simulasi. */
export function modeText(mode) {
  return MODE_TEXT[mode] ?? MODE_TEXT.SIMULASI;
}
