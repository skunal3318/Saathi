"""Bench check of the barometer height: lift the sensor a known height and back."""
from pathlib import Path
import argparse, csv, json, math, statistics as st,time
from contextlib import ExitStack
from saathi_dashboard import ROOT,loggers,read_rows,load_calib
from telemetry import Track, Decoder
from lift_test import cue

WINDOWS=((0,5),(15,25),(35,45))

def estimate(data,ref,control):
    flags=[]
    heights=[]
    pressures=[]
    result={}
    for (l,r),label in zip(WINDOWS,('initial','middle','final')):
        window=[z for z in data if l<=z[0]<r]
        fresh=[z for z in window if z[1] is not None]
        if len(fresh)<8*(r-l):raise ValueError('Too few pressure samples in '+label)
        heights.append(st.median(z[2] for z in fresh))
        still=[z for z in fresh if z[3]>=.75]
        if len(still)<.8*len(fresh):flags.append(label+' low stationary coverage')
        if len(still)<20:raise ValueError('Insufficient stationary samples in '+label)
        p=[z[1] for z in still]
        center=st.median(p)
        cutoff=max(6,3*1.4826*st.median(abs(x-center) for x in p))
        clean=[x for x in p if abs(x-center)<=cutoff]
        pressures.append(st.mean(clean))
        variation=st.pstdev(z[2] for z in fresh)
        rotation=max(z[4] for z in window)
        if rotation>15:flags.append(label+' motion')
        if variation>.20:flags.append(label+' pressure variation')
        result[label]=dict(samples=len(fresh),used=len(clean),filtered_sd_m=variation,
            pressure_pa=pressures[-1],peak_dps=rotation,temperature_c=st.mean(z[5] for z in fresh))
    a,b,c=heights
    result['v2_m']=[b-a,b-c,c-a]
    x,y,z=pressures
    rise,drop,offset=[44330*(1-(high/low)**.190295) for high,low in ((y,x),(y,z),(z,x))]
    result['v21_m']=[rise,drop,offset]
    if control:
        if max(abs(rise),abs(drop),abs(offset))>.20:flags.append('stationary shift')
        if max(z[4] for z in data)>15:flags.append('movement during control')
    else:
        if min(rise,drop)<=0:flags.append('wrong direction')
        if max(abs(rise-ref),abs(drop-ref))>.20:flags.append('reference mismatch')
    if abs(offset)>.20:flags.append('return drift')
    result.update(reference_m=0 if control else ref,control=control,flags=flags)
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--port',default='/dev/ttyUSB0')
    ap.add_argument('--height',type=float,default=.77)
    ap.add_argument('--control',action='store_true',help='Leave assembly untouched for the entire test')
    ap.add_argument('--replay',type=Path)
    args=ap.parse_args()
    if not math.isfinite(args.height) or args.height<=0:ap.error('Set a positive lift height')
    k=Track(load_calib(ROOT/'calib/accel_calib.json'),1.42)
    d=Decoder()
    data=[]
    start=None
    shown=-1
    with ExitStack() as stack:
        if args.replay:
            source=iter(read_rows(args.replay))
            report=None
        else:
            import serial
            port=stack.enter_context(serial.Serial(args.port,460800,timeout=.05,exclusive=True))
            files=loggers(stack,ROOT/'data')
            imu,both,health=map(csv.writer,files)
            report=Path(files[0].name).with_suffix('.json')
            print('Leave shoe on the floor throughout.' if args.control else 'Start on the floor. Follow the prompts.')
        begin=last=time.monotonic()
        while True:
            if args.replay:
                row=next(source,None)
                if row is None:break
                batch=[row]
            else:
                batch=d.feed(port.read(min(16384,max(port.in_waiting,1))))
            for row in batch:
                last=time.monotonic()
                if not args.replay:
                    imu.writerow(row[:8]);both.writerow(row)
                k.update(row)
                if k.gap:raise SystemExit('Data gap over 120 ms. Repeat.')
                if k.t>1 and k.t-k.b.last>.5:raise SystemExit('Pressure stale. Check sensors.')
                if k.b.base is None:continue
                if start is None:start=k.t
                data.append((k.t-start,row[10],k.b.h,k.f.still_s,math.degrees(math.hypot(*row[5:8])),row[11]))
            if d.fault:raise SystemExit(d.fault)
            now=time.monotonic()
            if now-last>6:raise SystemExit('No live packets. Check gateway and power.')
            if start is None and now-begin>80:raise SystemExit('No stable baseline. Check stillness and pressure.')
            elapsed=-1 if not data else data[-1][0]
            if not args.replay and k.t is not None and int(k.t)!=shown:
                shown=int(k.t)
                msg='KEEP STILL' if args.control or start is None else cue(elapsed)
                print(f'{shown:3}s  {msg:20} baseline {len(k.b.window)}/100   gaps {d.lost}  invalid {d.invalid}',flush=True)
                health.writerow([round(now-begin,3),k.n,d.lost,d.duplicate,d.invalid,d.tx,*(d.gw or ['']*4),msg])
                for f in files:f.flush()
            if elapsed>=45:break
        if not data or data[-1][0]<44.8:raise SystemExit('Incomplete trial.')
        result=estimate(data,args.height,args.control)
        for name in ['v2_m','v21_m']:
            a,b,c=result[name]
            print(f'{name}  rise {a:+.3f}  drop {b:+.3f}  return offset {c:+.3f} m')
        print('REVIEW: '+', '.join(result['flags']) if result['flags'] else 'No screening flags')
        if report:
            report.write_text(json.dumps(result,indent=2))
            print('Summary',report)
if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:print('Stopped. Partial CSVs closed.')
    except ValueError as e:raise SystemExit(str(e))
