"""Tes LinkBase (spec 004): laporan status firmware, keep-alive, riwayat serial, perintah manual."""
from app.servo_map import ServoAngles
from app.state import State, StateMachine
from tests.fakes import FakeLink


def test_keepalive_and_change_only():
    link = FakeLink()
    link.update(0.0)
    a = ServoAngles(100, 90, 0)
    assert link.send_angles(a, 1.0) is True
    assert link.send_angles(a, 1.05) is False      # sama & < 200 ms -> tidak dikirim
    assert link.send_angles(a, 1.25) is True       # keep-alive
    assert link.send_angles(ServoAngles(101, 90, 0), 1.26) is True   # berubah -> kirim


def test_setup_sent_after_ready():
    link = FakeLink()
    link.update(0.0)
    assert link.sent[:3] == ["S 3", "G 20 80", "K 0"]
    link.sent.clear()
    link.feed("READY")                             # ESP32 reboot -> setup dikirim ulang
    link.update(1.0)
    assert link.sent == ["S 3", "G 20 80", "K 0"]


def test_setup_sends_trim_after_grip():
    from app.config import config_from_dict
    link = FakeLink(config_from_dict({"servos": {"lengan2": {"trim": -4}}}))
    link.update(0.0)
    assert link.sent[:3] == ["S 3", "G 20 80", "K -4"]   # spec 005: trim servo lengan kanan


def test_set_arm_trim_sends_k():
    link = FakeLink()
    link.update(0.0)
    link.sent.clear()
    link.set_arm_trim(7)
    assert link.sent == ["K 7"]


def test_position_comes_from_firmware_report():
    link = FakeLink(echo_position=False)
    link.update(0.0)
    assert link.estimated_position() is None       # belum ada laporan
    link.feed("T 93 87 20 | 120 60 80 | AKTIF")
    link.update(0.1)
    assert link.estimated_position() == (93, 87, 20)
    assert link.last_status.target == (120, 60, 80) and link.last_status.state == "AKTIF"


def test_stale_reports_mean_disconnected():
    link = FakeLink(echo_position=False)
    link.feed("T 90 90 20 | 90 90 20 | PULANG")
    link.update(10.0)
    assert link.status_stale(10.5) is False
    assert link.status_stale(11.9) is False
    assert link.status_stale(12.5) is True         # > 2 s tanpa laporan


def test_firmware_without_reports_is_never_stale():
    link = FakeLink(echo_position=False)
    link.update(0.0)
    assert link.status_stale(100.0) is False       # firmware lama tanpa laporan T


def test_t0_disables_stale_check():
    link = FakeLink(echo_position=False)
    link.feed("T 90 90 20 | 90 90 20 | PULANG")
    link.update(10.0)
    assert link.send_manual("T 0", 10.5)
    assert link.status_stale(30.0) is False        # laporan sengaja dimatikan
    assert link.send_manual("t 1", 31.0)
    assert link.status_stale(32.0) is False        # beri waktu laporan pertama datang
    assert link.status_stale(33.5) is True


def test_traffic_has_everything_log_stays_short():
    link = FakeLink()
    link.update(0.0)
    link.send_angles(ServoAngles(120, 60, 1), 0.5)
    link.feed("INFO terhubung")
    link.update(0.6)
    texts = [(t.direction, t.text) for t in link.traffic]
    assert ("tx", "A 120 60 1") in texts
    assert ("rx", "INFO terhubung") in texts
    assert any(d == "rx" and t.startswith("T ") for d, t in texts)
    assert not any("A 120" in ln or ln.startswith("< T ") for ln in link.log)   # log tanpa A dan T
    assert "< INFO terhubung" in link.log
    assert "INFO terhubung" not in link.replies
    seqs = [t.seq for t in link.traffic]
    assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs)
    assert [t.seq for t in link.traffic_since(seqs[-2])] == [seqs[-1]]


def test_send_manual_validates_line():
    link = FakeLink()
    link.update(0.0)
    assert link.send_manual("  P  ")
    assert link.sent[-1] == "P"
    assert not link.send_manual("")
    assert not link.send_manual("A " + "9" * 70)
    assert not link.send_manual("A 9é 9 0")
    assert link.traffic[-1].direction == "sys"


def test_send_manual_fails_when_not_connected():
    link = FakeLink(ready=False)
    assert not link.send_manual("P")
    assert link.traffic[-1].direction == "sys" and "gagal" in link.traffic[-1].text


def test_state_machine():
    sm = StateMachine(idle_timeout_s=3)
    assert sm.update(False, 0) == State.IDLE
    assert sm.update(True, 1) == State.LIVE
    assert sm.update(False, 2) == State.LIVE       # hilang sebentar -> tetap LIVE
    assert sm.update(False, 4.5) == State.IDLE
    sm.update(True, 5)
    sm.toggle_estop()
    assert sm.update(True, 6) == State.ESTOP       # tangan tidak bisa membatalkan E-STOP
    sm.toggle_estop()
    assert sm.state == State.IDLE
