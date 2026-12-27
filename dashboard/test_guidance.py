import math
import unittest
from guidance import Alarm, Guide
from wrist import encode, decode, Receiver
from saathi_dashboard import display
from telemetry import Track


class Checks(unittest.TestCase):
    def test_turn(self):
        g=Guide(0)
        g.add((1.5,0))
        g.add((1.5,1.5))
        self.assertIn((1.5,0),g.points)
        self.assertTrue(g.begin((1.5,1.5)))
        g.update((1.5,1.5),math.pi/2,True)
        self.assertEqual(g.cue,'U-TURN')
        g.update((1.5,0),-math.pi/2,True)
        self.assertEqual(g.cue,'RIGHT')
        g.update((1.5,0),math.pi/2,True)
        self.assertEqual(g.cue,'LEFT')
        g.update((0,0),0,True)
        self.assertEqual(g.cue,'NEAR START')

    def test_order(self):
        g=Guide()
        g.add((0,-2.2))
        g.add((0,-4.1))
        self.assertEqual(len(g.points),5)
        g.begin((0,-4.1))
        g.update((2.5,-3),0,True)
        self.assertEqual(g.cue,'OFF ROUTE')
        g.update((0,-3),0,False)
        self.assertEqual(g.index,3)
        g.stop('LEVEL CHANGE')
        g.update((0,-3),0,True)
        self.assertIsNone(g.angle)

    def test_strides(self):
        # The foot lands beyond a breadcrumb without coming within reach of it.
        g=Guide()
        for y in (-2.2,-4.1,-6.0):
            g.add((0,y))
        self.assertEqual(len(g.points),7)
        g.begin((0,-6.0))
        g.update((.3,-4.3),math.pi,True)
        self.assertEqual((g.index,g.cue),(3,'STRAIGHT'))
        g.update((2.6,-3.0),math.pi/2,True)
        self.assertEqual(g.cue,'OFF ROUTE')
        g.update((.2,-1.6),math.pi/2,True)
        self.assertEqual(g.index,1)
        g.update((.4,-.7),math.pi/2,True)
        self.assertEqual(g.cue,'NEAR START')
        g.update((0,1.0),0,True)
        self.assertEqual(g.cue,'NEAR START')
        g.update((0,1.6),0,True)
        self.assertEqual(g.cue,'LEFT ENTRY AREA')

    def test_latch(self):
        a=Alarm()
        a.update(30,'ALARM')
        a.update(31,'OK')
        self.assertEqual(a.latched,'ALARM')
        self.assertEqual(a.command('x',32),'CLEAR ALERT')
        a.command('m',33)
        a.update(39,'OK')
        self.assertEqual(a.command('y',39),'IGNORED')
        a.command('m',40)
        a.command('y',41)
        self.assertEqual(a.latched,'MAYDAY')

    def test_hold(self):
        k=Track(None,1.32)
        k.ready_at=1
        self.assertEqual(display(k,'NO LIVE DATA')[0],'HOLD')
        k.alert.latched='ALARM'
        self.assertEqual(display(k,'READY / still')[0],'HOLD')

    def test_protocol(self):
        r=Receiver()
        a=encode(2**32-1,100,'LEFT','OK',45,.95,-1)
        b=encode(0,200,'HOLD','ALARM',None,None,0)
        self.assertEqual(len(a),23)
        self.assertEqual(decode(a)[4:],(450,95,-1))
        self.assertTrue(r.accept(a,1))
        self.assertFalse(r.accept(a,1.1))
        self.assertTrue(r.accept(b,1.2))
        self.assertFalse(r.accept(a,1.3))
        self.assertIsNone(r.current(2.3))
        with self.assertRaises(ValueError):
            decode(a[:-1]+bytes([a[-1]^1]))
