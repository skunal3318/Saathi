import unittest, math, struct, zlib
from drivers import make_decoder, SIDecoder, HEADER, SAMPLE
from telemetry import Track
from landings import Landings
from route import ReturnTrack
from types import SimpleNamespace
from pathlib import Path

def row(i):
    return (i,i*.005,0.,0.,9.80665,0.,0.,0.,*((i//20,i*.005,99000.,20.) if i%20==0 else (None,)*4))

class Tests(unittest.TestCase):
    def test_legacy(self):
        from saathi_dashboard import read_rows,LEGACY
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"old.csv"
            p.write_text(LEGACY+"\n0,0,0,0,9.80665,0,0,0\n")
            self.assertEqual(list(read_rows(p))[0][-4:],(None,)*4)
    def test_packet_scaling_crc(self):
        d=make_decoder()
        data=HEADER.pack(0x5341,2,0,12,1,10,1,45000,99000,200,0)+b''.join(
            SAMPLE.pack(i*5000,0,0,2048,164,0,0) for i in range(10))
        line=b'@'+(data+struct.pack('<I',zlib.crc32(data))).hex().encode()+b'\n'
        self.assertFalse(list(d.feed(line[:10])))
        out=list(d.feed(line[10:]))
        self.assertEqual(len(out),10)
        self.assertAlmostEqual(out[0][4],9.80665)
        self.assertAlmostEqual(out[0][5],math.radians(10))
        self.assertEqual(out[-1][-2],99000)
        self.assertFalse(list(d.feed(line)))
        self.assertEqual(d.duplicate,1)
        self.assertFalse(list(d.feed(line[:9]+b'aa'+line[11:])))
        self.assertEqual(d.invalid,1)

    def test_si(self):
        d=make_decoder(Path(__file__).resolve().parents[1]/'profiles/si_csv.json')
        self.assertIsInstance(d,SIDecoder)
        self.assertEqual(len(list(d.feed(b'1,0,0,0,9.8,0,0,0,,,,\n'))),1)
        self.assertFalse(list(d.feed(b'2,0,0,nan,0,0,0,0,,,,\n')))
        self.assertEqual(d.invalid,1)

    def test_alarm(self):
        k=Track(None,1.32)
        for i in range(14001):
            k.update(row(i))
            if i==5000:
                self.assertEqual(k.f.alarm,'OK')
                self.assertFalse(k.cancel())
            if i==7400:
                self.assertEqual(k.f.alarm,'PRE-ALARM')
                self.assertTrue(k.cancel())
                self.assertEqual(k.f.alarm,'OK')
            if i==11000:
                self.assertEqual(k.f.alarm,'OK')
            if i==11600:
                self.assertEqual(k.f.alarm,'PRE-ALARM')
        self.assertEqual(k.f.alarm,'ALARM')
        self.assertFalse(k.cancel())
        self.assertTrue(14<k.ready_at<16)
        k.update((14001,70.005,0,0,9.80665,0,0,1,None,None,None,None))
        self.assertEqual(k.f.alarm,'OK')

    def test_gap(self):
        k=Track(None,1.32)
        k.update(row(0));k.update(row(120))
        self.assertEqual(k.recoveries,1)
        for i in range(121,1000):
            k.update(row(i))
        k.update(row(1021))      # two packets lost in a row: bridged
        self.assertFalse(k.gap)
        for i in range(1022,1100):
            k.update(row(i))
        k.update(row(1131))      # three lost: the track stops
        self.assertTrue(k.gap)

    def test_corridor(self):
        r=ReturnTrack()
        r.observe((0,0),0,3,0)
        r.observe((4,0),0,3,0)
        r.observe((1.9,.2),math.pi,0,0)
        self.assertIsNotNone(r.delta)
        self.assertAlmostEqual(math.dist((4,0),r.apply((1,.2))),math.hypot(3,.2))
        r.observe((0,0),0,2,0)
        self.assertIsNone(r.delta)

    def trial(self,moves,mode="auto"):
        e=Landings(mode,.20)
        e.moves=[(x,1) for x in moves]
        b=SimpleNamespace(h=1.2,landing=[(1,1.2)]*35,anchor=0,last=5,floor=0,rise=1.2)
        e.check(5,SimpleNamespace(still_s=5),b)
        return e

    def test_alternating(self):
        self.assertEqual(self.trial([.4,.4,.4]).up,6)
        self.assertEqual(self.trial([.4,.4,.4],"step-to").up,3)
        self.assertEqual(self.trial([.4,.4,.2]).up,5)

if __name__=="__main__":
    unittest.main()
