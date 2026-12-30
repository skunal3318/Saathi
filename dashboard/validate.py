"""Replay the campaign archives in data/campaigns in chronological order without extracting them.

The campaigns were recorded with the breakout sensor, so its calibration is used here.
"""
import csv, zipfile, io, sys
from saathi_dashboard import Track, ROOT, load_calib
from math import hypot

def replay(z,name):
    cal=load_calib(ROOT/'calib/accel_calib_breakout.json')
    def fresh():
        return Track(cal,1.32,corridor=True)
    k=fresh()
    actions={}
    side=name.replace('_combined.csv','_health.csv')
    if side in z.namelist():
        with z.open(side) as h:
            for r in csv.DictReader(io.TextIOWrapper(h)):
                if r['status'] in ('RESET TRACK','CANCEL PRE-ALARM'):
                    actions.setdefault(int(r['imu_rows']),[]).append(r['status'])
    alarms=[]
    with z.open(name) as raw:
        rows=csv.reader(io.TextIOWrapper(raw))
        next(rows)
        for idx,r in enumerate(rows,1):
            old=k.f.alarm
            k.update(tuple(float(x) if x else None for x in r))
            if k.f.alarm!=old:
                alarms.append('%s@%.2f'%(k.f.alarm,k.t))
            for action in actions.get(idx,[]):
                if action=='RESET TRACK':
                    k=fresh()
                else:
                    k.cancel()
    f=k.f
    return [name,idx,k.gap,round(k.ready_at or 0,2),k.est.up,k.est.down,
            '/'.join(k.est.gaits),'/'.join(str(x[1]) for x in k.est.accepted),
            round(hypot(*f.p[:2]),4),round(hypot(*k.route.apply(f.p[:2])),4)
            if k.route.delta is not None else '',k.route.label,' '.join(alarms)]
if __name__=='__main__':
    out=csv.writer(sys.stdout)
    out.writerow('file rows gap ready_s up down gaits floors raw_m corridor_m turn alarms'.split())
    for path in sys.argv[1:]:
        with zipfile.ZipFile(path) as z:
            for n in sorted(z.namelist()):
                if n.endswith('_combined.csv'):
                    out.writerow(replay(z,n))
                    sys.stdout.flush()
