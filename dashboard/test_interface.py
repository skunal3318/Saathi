"""Exercise the actual Matplotlib callback and CSV logger using a simulated serial link."""
import csv, sys, types, tempfile, unittest, io
from contextlib import redirect_stdout
from unittest.mock import patch
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib.backend_bases import KeyEvent
import matplotlib.pyplot as plt
import saathi_dashboard as ui

class Port:
    in_waiting=16000
    def __init__(self,*args,**kwargs):
        self.n=0
    def __enter__(self):
        return self
    def __exit__(self,*args):
        pass
    def reset_input_buffer(self):
        pass
    def close(self):
        pass
    def open(self):
        pass
    def read(self,size):
        if self.n in (400,7600,8000):
            canvas=plt.gcf().canvas
            key='q' if self.n==8000 else 'c'
            canvas.callbacks.process('key_press_event',KeyEvent('key_press_event',canvas,key=key))
            if key=='q':
                return b''
        lines=[]
        for i in range(self.n,self.n+200):
            bmp=f"{i//20},{i/200},99000,20" if i%20==0 else ",,,"
            lines.append(f"{i},{i/200},0.254654,-0.045221,10.1262,0,0,0,{bmp}\n")
        self.n+=200
        return ''.join(lines).encode()

class Interface(unittest.TestCase):
    def test_key_and_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            args=['dashboard','--profile',str(ui.ROOT/'profiles/si_csv.json'),'--log-dir',folder]
            with patch.dict(sys.modules,{'serial':types.SimpleNamespace(Serial=Port)}),patch.object(sys,'argv',args),redirect_stdout(io.StringIO()):
                ui.main()
            with next(Path(folder).glob('*health.csv')).open() as h:
                actions=[(r['imu_rows'],r['status']) for r in csv.DictReader(h) if 'CANCEL' in r['status']]
            self.assertEqual(actions,[('400','CANCEL IGNORED'),('7600','CANCEL PRE-ALARM')])
            out=io.StringIO()
            args=['dashboard','--replay',str(next(Path(folder).glob('*combined.csv'))),'--headless','--speed','0']
            with patch.object(sys,'argv',args),redirect_stdout(out):
                ui.main()
            self.assertIn("Timer 2.0s",out.getvalue())
            self.assertNotIn("outside current",out.getvalue())
if __name__=='__main__':
    unittest.main()
