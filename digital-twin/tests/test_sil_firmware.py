"""Tes skenario terhadap firmware ESP32 ASLI yang dijalankan di laptop (SIL, jam terkendali).

Setiap tes menjalankan ArmRobot.ino lewat program SIL: perintah serial masuk, balasan dan sudut
servo yang benar-benar ditulis firmware keluar. Jam manual: `#ADV <ms>` memajukan waktu.
"""
import math

import pytest

from app import sil

pytestmark = pytest.mark.skipif(sil.find_gxx() is None, reason="g++ tidak ditemukan")

HOME = (90, 90, 20)
SETTLE = ["#ADV 300"]          # lewati boot (READY setelah delay 200 ms) sebelum skenario


@pytest.fixture(scope="module")
def exe(tmp_path_factory):
    return sil.build_sil(build_dir=tmp_path_factory.mktemp("sil")).exe


def run(exe, lines):
    return sil.run_sil_script(lines, exe=exe)


def steps(run_result, idx):
    """Perubahan sudut servo ke-idx antar laporan POS berturut-turut."""
    vals = [p[idx + 1] for p in run_result.positions]
    return [b - a for a, b in zip(vals, vals[1:])]


def test_boot_ready_and_home(exe):
    r = run(exe, [])
    assert r.replies == ["READY"]
    assert r.positions[0][1:] == HOME


def test_ping(exe):
    assert run(exe, ["P"]).replies == ["READY", "OK"]


def test_rate_limit_3_deg_per_tick(exe):
    r = run(exe, [*SETTLE, "A 150 90 0", "#ADV 500"])
    assert max(abs(d) for d in steps(r, 0)) == 3
    assert r.pos_at(r.positions[-1][0])[0] == 150
    t0 = next(p[0] for p in r.positions if p[1] != 90)
    assert r.pos_at(t0 + 100)[0] - 90 <= 3 * 6       # 100 ms = 5 tick (+1 karena fase tick)


def test_watchdog_hold_then_home(exe):
    r = run(exe, [*SETTLE, "A 120 90 0", "#ADV 900", "#ADV 9000", "#ADV 1000"])
    t_a = 300
    assert r.pos_at(t_a + 900)[0] == 120              # sampai target
    assert r.pos_at(t_a + 9900)[0] == 120             # > 1 s tanpa A: tahan, belum pulang
    assert r.pos_at(t_a + 10900)[0] == 90             # > 10 s: pulang ke home
    homing = [d for d in steps(r, 0) if d < 0]
    assert homing and all(d == -1 for d in homing)    # pulang pelan 1°/tick


@pytest.mark.parametrize("line, reply", [
    ("A 1 2", "ERR perintah tidak dikenal"),
    ("X", "ERR perintah tidak dikenal"),
    ("A a b c", "ERR angka tidak valid"),
    ("A 90 90 5", "ERR grip harus 0 atau 1"),
    ("S 0", "ERR S harus 1..30"),
    ("G 10 200", "ERR G harus 0..180"),
    ("A " + "9" * 70, "ERR baris terlalu panjang"),
])
def test_invalid_lines_reply_err(exe, line, reply):
    assert run(exe, [line]).replies == ["READY", reply]


def test_clamp_to_firmware_limits(exe):
    r = run(exe, [*SETTLE, "A 0 0 0", "#ADV 2000"])
    assert r.pos_at(2300)[:2] == (20, 30)
    r = run(exe, [*SETTLE, "A 200 200 1", "#ADV 2000"])
    assert r.pos_at(2300) == (160, 160, 80)


def test_speed_and_grip_commands(exe):
    r = run(exe, [*SETTLE, "S 5", "G 10 70", "A 140 90 1", "#ADV 1000"])
    assert r.replies == ["READY", "OK", "OK"]
    assert max(abs(d) for d in steps(r, 0)) == 5
    assert r.pos_at(1300)[2] == 70


def test_waving_2hz_for_10s(exe):
    """Tangan melambai 2 Hz selama 10 detik, perintah A tiap 33 ms (~30 fps kamera)."""
    lines, t = list(SETTLE), 0
    while t < 10_000:
        base = round(90 + 30 * math.sin(2 * math.pi * 2 * t / 1000))
        lines += [f"A {base} 90 0", "#ADV 33"]
        t += 33
    r = run(exe, lines)
    assert r.replies == ["READY"]                       # tidak ada ERR, tidak ada balasan untuk A
    assert max(abs(d) for d in steps(r, 0)) <= 3       # rate limit tetap dijaga
    bases = [p[1] for p in r.positions if p[0] > 1000]
    assert min(bases) <= 72 and max(bases) >= 108      # benar-benar bolak-balik (tertinggal dari target)
    reversals = sum(1 for a, b in zip(steps(r, 0), steps(r, 0)[1:]) if a * b < 0)
    assert reversals >= 30                             # ~40 pembalikan arah dalam 10 s
    assert r.positions[-1][0] >= 10_000                # firmware terus bergerak: watchdog tidak aktif
