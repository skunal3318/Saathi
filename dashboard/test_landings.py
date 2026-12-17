import unittest
from types import SimpleNamespace
from landings import Landings

class Tests(unittest.TestCase):
    def setUp(self):
        self.e = Landings()
        self.f = SimpleNamespace(still_s=5)
        self.b = SimpleNamespace(anchor=0., floor=0, h=1.32, rise=1.32,
                                 landing=[(i/10,1.32) for i in range(40)], last=4.)
    def test_pressure_alone(self):
        self.e.check(4.,self.f,self.b)
        self.assertEqual(self.b.floor,0)
    def test_stale(self):
        self.e.moves = [(.22,1)]*6
        self.e.check(6.,self.f,self.b)
        self.assertEqual(self.b.floor,0)
    def test_opposite(self):
        self.e.moves = [(-.22,1)]*6
        self.e.check(4.,self.f,self.b)
        self.assertEqual(self.b.floor,0)
    def test_six(self):
        self.e.moves = [(.22,1)]*6
        for _ in range(2):
            self.e.check(4.,self.f,self.b)
        self.assertEqual((self.b.floor,self.e.up),(1,6))
    def test_no_split_without_bursts(self):
        self.e.contact(5.,.42)
        self.assertEqual(self.e.moves,[(.42,1)])

if __name__ == '__main__':
    unittest.main()
