"""Wearable event packets: decoding, repeats and the effect on the alert latch."""
import struct, unittest, zlib
from drivers import make_decoder, EVENT, NAV
from guidance import Alarm


def line(code, number, session=7, magic=0x4553):
    body = EVENT.pack(magic, 1, code, session, number, 123456)
    return b"!" + (body + struct.pack("<I", zlib.crc32(body))).hex().encode() + b"\n"


class Events(unittest.TestCase):
    def test_decode_and_repeats(self):
        d = make_decoder()
        list(d.feed(line(1, 1) * 3 + b"# SAATHI imu 200.0 Hz\n" + line(7, 2) + line(7, 2)))
        self.assertEqual(list(d.events), ["CANCEL", "ALARM"])
        self.assertEqual(d.invalid, 0)

    def test_rejects_damage(self):
        d = make_decoder()
        good = line(3, 5)
        list(d.feed(good[:10] + b"0" + good[11:] if good[10:11] != b"0" else good[:10] + b"1" + good[11:]))
        list(d.feed(line(99, 6)))           # unknown code
        list(d.feed(line(1, 7, magic=0x5341)))
        self.assertFalse(d.events)
        self.assertEqual(d.invalid, 3)

    def test_wearable_report(self):
        # Same layout as struct NavReport in firmware/src/saathi_frame.h.
        self.assertEqual(NAV.size + 4, 48)
        body = NAV.pack(0x4E53, 1, 1 | 2 | 8, 7, 12, 99, -1240, 35, 1520, -18, -1, 3, 21,
                        -355, 90, 16, 410, 0)
        text = b"$" + (body + struct.pack("<I", zlib.crc32(body))).hex().encode() + b"\n"
        d = make_decoder()
        list(d.feed(text))
        w = d.device
        self.assertEqual((w["x"], w["y"], w["path"], w["floor"]), (-12.4, 0.35, 15.2, -1))
        self.assertEqual((w["cue"], w["angle"], w["range"]), ("RIGHT", -35.5, 0.9))
        self.assertTrue(w["aligned"] and w["returning"] and not w["gap"])
        self.assertEqual(d.invalid, 0)
        list(d.feed(text[:20] + (b"1" if text[20:21] != b"1" else b"2") + text[21:]))
        self.assertEqual(d.invalid, 1)

    def test_device_alarm_latches(self):
        a = Alarm()
        self.assertEqual(a.command("a", 10.0), "DEVICE ALARM")
        self.assertEqual(a.latched, "ALARM")
        self.assertEqual(a.command("a", 11.0), "DEVICE ALARM")
        self.assertEqual(a.latched, "ALARM")
        self.assertEqual(a.command("x", 12.0), "CLEAR ALERT")


if __name__ == "__main__":
    unittest.main()
