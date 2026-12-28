"""Transport adapters. All output is SI with timestamps in seconds."""
import struct, math, zlib, json
from collections import deque
from pathlib import Path
MASK = 0xFFFFFFFF
HEADER = struct.Struct("<HBB5IihH")
SAMPLE = struct.Struct("<I6h")
EVENT = struct.Struct("<HBB3I")
# Notices sent by the wearable when the wearer acts on the alarm.
NOTICES = {1: "CANCEL", 2: "MAYDAY REQUEST", 3: "MAYDAY CONFIRM", 4: "CLEAR",
           5: "RETURN", 6: "PRE-ALARM", 7: "ALARM",
           # every gesture the wrist sensor recognised, used or not
           8: "GLOVE SWIPE", 9: "GLOVE HOLD"}
# Position and guidance computed on the wearable itself, twice a second.
NAV = struct.Struct("<HBB3I2iIhbBHhHHHH")
CUES = ("OUTBOUND", "STRAIGHT", "LEFT", "RIGHT", "U-TURN", "WAIT FOR STANCE", "OFF ROUTE",
        "NEAR START", "UNCERTAIN STRIDE", "LEVEL CHANGE", "LEFT ENTRY AREA", "DATA GAP",
        "ROUTE FULL")
LEGACY = "seq,t_s,ax,ay,az,gx,gy,gz"
FULL = LEGACY + ",bmp_seq,bmp_t_s,pressure_pa,temp_c"


class GatewayDecoder:
    def __init__(self, accel=2048., gyro=16.4):
        self.accel, self.gyro = accel, gyro
        self.session = self.number = self.last = self.bmp = None
        self.elapsed = self.invalid = self.duplicate = self.lost = self.tx = 0
        self.gw = None
        self.fault = ""
        self.startup_invalid = 0
        self.buf = b""
        self.events = deque()
        self.event_number = None
        self.device = None      # latest report from the wearable's own navigation

    def feed(self, chunk):
        *lines, self.buf = (self.buf + chunk).split(b"\n")
        if len(self.buf) > 4096:
            self.buf = self.buf[-393:]
            self.invalid += 1
        for line in lines:
            line = line.rstrip(b"\r")
            if line.startswith(b"# gw "):
                try:
                    values = tuple(map(int, line.split()[2:]))
                    if len(values) != 4:
                        raise ValueError
                    self.gw = values
                except ValueError:
                    self.invalid += 1
            elif line.startswith(b"# fatal"):
                self.fault = line.decode(errors="replace")[:65]
            elif line.startswith(b"@") and len(line) == 393:
                try:
                    yield from self.unpack(bytes.fromhex(line[1:].decode("ascii")))
                except (ValueError, struct.error):
                    self.invalid += 1
            elif line.startswith(b"!") and len(line) == 41:
                try:
                    self.notice(bytes.fromhex(line[1:].decode("ascii")))
                except ValueError:
                    self.invalid += 1
            elif line.startswith(b"$") and len(line) == 97:
                try:
                    self.report(bytes.fromhex(line[1:].decode("ascii")))
                except ValueError:
                    self.invalid += 1
            elif line and not line.startswith(b"#"):
                self.invalid += 1

    def report(self, packet):
        """Keep the wearable's own position estimate for display and logging."""
        if zlib.crc32(packet[:-4]) != int.from_bytes(packet[-4:], "little"):
            raise ValueError("CRC")
        (magic, ver, flags, sid, number, _, x, y, path, height, floor, cue, steps, angle, rng,
         crumbs, filter_us, dropped) = NAV.unpack_from(packet)
        if (magic, ver) != (0x4E53, 1) or cue >= len(CUES):
            raise ValueError("report header")
        self.device = {
            "session": sid, "number": number,
            "aligned": bool(flags & 1), "returning": bool(flags & 2), "gap": bool(flags & 4),
            "calibrated": bool(flags & 16), "baro_ready": bool(flags & 32),
            "x": x / 100, "y": y / 100, "path": path / 100, "height": height / 100,
            "floor": floor, "steps": steps, "cue": CUES[cue],
            "angle": angle / 10 if flags & 8 else None,
            "range": rng / 100, "breadcrumbs": crumbs, "filter_us": filter_us,
            "dropped": dropped,
        }

    def notice(self, packet):
        """Queue one wearable event. Each is sent three times; keep the first."""
        if zlib.crc32(packet[:-4]) != int.from_bytes(packet[-4:], "little"):
            raise ValueError("CRC")
        magic, ver, code, sid, number, _ = EVENT.unpack_from(packet)
        if (magic, ver) != (0x4553, 1) or code not in NOTICES:
            raise ValueError("event header")
        if (sid, number) != self.event_number:
            self.event_number = (sid, number)
            self.events.append(NOTICES[code])

    def unpack(self, packet):
        if len(packet) != 196 or zlib.crc32(packet[:-4]) != int.from_bytes(
            packet[-4:], "little"
        ):
            raise ValueError("CRC or length")
        magic, ver, code, sid, num, seq, bid, bt, pa, temp, self.tx = (
            HEADER.unpack_from(packet)
        )
        if (magic, ver) != (0x5341, 2):
            raise ValueError("version")
        if self.session is None:
            self.startup_invalid = self.invalid
            self.session = sid
        if self.session != sid:
            self.fault = "Changed sender or reboot. Restart dashboard."
            return
        if self.number is not None:
            delta = (num - self.number) & MASK
            if not 0 < delta < 2**31:
                self.duplicate += 1
                return
            self.lost += delta - 1
        self.number = num
        if code:
            self.fault = {
                1: "IMU fault",
                2: "BMP fault",
                3: "Sensor ID/config fault",
            }.get(code, "Unknown fault")
        if self.fault:
            return
        samples = list(SAMPLE.iter_unpack(packet[HEADER.size : -4]))
        for j, (us, *v) in enumerate(samples):
            if self.last is not None:
                dt = (us - self.last) & MASK
                if dt == 0 or dt >= 2**31:
                    self.fault = "Invalid sample clock"
                    return
                self.elapsed += dt
            self.last = us
            bar = (None,) * 4
            if j == 9 and bid and bid != self.bmp:
                age = (us - bt) & MASK
                if age < 500000 and 30000 <= pa <= 110000 and -400 <= temp <= 850:
                    bar = (bid, (self.elapsed - age) / 1e6, pa, temp / 10)
                    self.bmp = bid
                else:
                    self.invalid += 1
            yield (
                (seq + j) & MASK,
                self.elapsed / 1e6,
                *(x * 9.80665 / self.accel for x in v[:3]),
                *(math.radians(x / self.gyro) for x in v[3:]),
                *bar,
            )


class SIDecoder(GatewayDecoder):
    """Line-delimited SI format, with 12 columns."""
    def feed(self,chunk):
        *lines,self.buf=(self.buf+chunk).split(b'\n')
        if len(self.buf)>4096:
            self.buf=b''
            self.invalid+=1
        for raw in lines:
            try:
                line=raw.decode('ascii').strip()
                if line in ('',FULL):
                    continue
                parts=line.split(',')
                if len(parts)!=12:
                    raise ValueError
                seq=int(parts[0])
                values=tuple(float(x) for x in parts[1:8])
                if not all(map(math.isfinite,values)):
                    raise ValueError
                bar=(None,)*4
                if any(parts[8:]):
                    bar=tuple(float(x) for x in parts[8:])
                    if not all(map(math.isfinite,bar)) or not (30000<=bar[2]<=110000 and
                           0<=values[0]-bar[1]<.5):
                        raise ValueError
                if self.number is None:
                    self.startup_invalid=self.invalid
                else:
                    delta=(seq-self.number)&MASK
                    if delta==0:
                        self.duplicate+=1
                        continue
                    if delta>2**31:
                        self.fault="Source sequence reset"
                        return
                    self.lost+=delta-1
                self.number=seq
                yield (seq,*values,*bar)
            except (ValueError,OverflowError):
                self.invalid+=1

def make_decoder(profile=None):
    settings=json.loads(Path(profile).read_text()) if profile else {}
    driver=settings.pop("driver","gateway_v2")
    if driver=="si_csv" and not settings:
        return SIDecoder()
    if driver!="gateway_v2" or set(settings)-{"accel","gyro"}:
        raise ValueError("Unsupported driver or profile fields")
    if any(not math.isfinite(x) or x<=0 for x in settings.values()):
        raise ValueError("Scale factors must be finite and positive")
    return GatewayDecoder(**settings)
