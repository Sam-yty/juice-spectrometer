import csv
import time
from pathlib import Path
from datetime import datetime
import argparse
import json
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Polygon

DATA = Path(__file__).resolve().parents[1] / "data" / "measurements"
W = np.array([405,425,450,475,515,550,555,600,640,690,745,855])
GAIN, ATIME, ASTEP = 256, 99, 599
FULL_SCALE = min(65535, (ATIME+1)*(ASTEP+1))
# Provisional digital near-ceiling warning, not an analog saturation test.
LIMIT = 0.95 * FULL_SCALE
SPECTRUM_CMAP = LinearSegmentedColormap.from_list('spectrum', [
    ((w-405)/450, c) for w,c in [
        (405,'#7828db'),(425,'#4a20dd'),(450,'#1558ff'),(475,'#00b6ed'),
        (515,'#23d340'),(550,'#9be21f'),(580,'#ffdf22'),(600,'#ff9c16'),
        (640,'#ed3528'),(690,'#a3283b'),(720,'#713747'),(745,'#777b86'),(855,'#a2a9b8')]])

def draw_colour_transmission(ax, values, valid, upper=None):
    """Colour-fill measured transmission; do not bridge invalid channels."""
    ax.clear(); ax.set_facecolor('#152132')
    values=np.asarray(values,dtype=float)
    good=np.asarray(valid,dtype=bool)&np.isfinite(values)
    finite=values[good]
    top=upper if upper is not None else max(100.0,float(finite.max())*1.1 if finite.size else 100.0)
    indices=np.flatnonzero(good)
    for run in np.split(indices,np.flatnonzero(np.diff(indices)>1)+1):
        if len(run)<2: continue
        xx=np.linspace(W[run[0]],W[run[-1]],400)
        yy=np.interp(xx,W[run],values[run])
        fill=ax.imshow(np.tile(xx,(2,1)),extent=[xx[0],xx[-1],0,top],origin='lower',aspect='auto',cmap=SPECTRUM_CMAP,norm=Normalize(405,855),alpha=.95)
        clip=Polygon(np.vstack([[xx[0],0],np.column_stack([xx,yy]),[xx[-1],0]]),closed=True,transform=ax.transData)
        fill.set_clip_path(clip)
        ax.plot(xx,yy,color='#f7f9fc',lw=1.7)
    ax.plot(W[good],values[good],'o',mfc='#152132',mec='white',ms=6,zorder=4)
    if (~good).any():
        ax.plot(W[~good],np.full((~good).sum(),.035),'rx',transform=ax.get_xaxis_transform(),label='Invalid channel')
        ax.legend(loc='lower left')
    ax.set(xlim=(395,865),ylim=(0,top),xlabel='Wavelength (nm)',ylabel='Transmittance (%)',title='LIVE calibrated transmission | LED ON | Q/Esc to return')
    ax.set_xticks(W);ax.tick_params(axis='x',labelrotation=55)
    ax.grid(alpha=.18,color='white');ax.spines[['top','right']].set_visible(False)
    notes=['Measured channels; line is a visual guide | Grey: long wavelengths']
    if np.any(finite>100): notes.append('T > 100%: check reference / sample')
    if upper is not None and np.any(finite>upper): notes.append('Above display range')
    ax.text(.01,.98,'\n'.join(notes),va='top',transform=ax.transAxes,color='#dce5f3',fontsize=8)

def reference_array(rows, kind):
    """Validate saved reference frames before reusing them."""
    if len(rows)<2: raise ValueError('Reference needs at least two frames')
    expected_led=int(kind!='dark')
    for row in rows:
        if row['kind']!=kind or int(row['led'])!=expected_led:
            raise ValueError('Reference kind/LED mismatch')
        if tuple(int(row[k]) for k in ('gain','atime','astep'))!=(GAIN,ATIME,ASTEP):
            raise ValueError('Reference sensor settings mismatch')
    x=np.array([[float(row[f'raw_{w}']) for w in W] for row in rows])
    if not np.isfinite(x).all() or (x<0).any() or (x>=LIMIT).any():
        raise ValueError('Invalid or near-ceiling reference readings')
    frames=[int(row['frame']) for row in rows]
    if len(set(frames))!=len(frames): raise ValueError('Duplicate reference frames')
    return x

def load_references(data_dir):
    cache=data_dir/'calibration.json'
    if cache.exists():
        try:
            saved=json.loads(cache.read_text(encoding='utf-8'))
            reference_array(saved['dark'],'dark'); reference_array(saved['water'],'water')
            return saved
        except (ValueError,KeyError,TypeError,OSError) as e:
            print('Skipping saved calibration:',e)
    # Find a measured pair from one session; never silently mix sessions.
    for path in sorted(data_dir.glob('*/*/frames.csv'),reverse=True):
        try:
            with path.open(newline='',encoding='utf-8') as f: rows=list(csv.DictReader(f))
            groups={}
            for row in rows: groups.setdefault(row['capture_id'],[]).append(row)
            for water_rows in reversed(list(groups.values())):
                if water_rows[0]['kind']!='water': continue
                pair=water_rows[0]['reference_id'].split('+')
                if len(pair)!=2 or pair[0] not in groups: continue
                dark_rows=groups[pair[0]]
                reference_array(dark_rows,'dark'); reference_array(water_rows,'water')
                return {'dark':dark_rows,'water':water_rows,'sources':{'dark':str(path),'water':str(path)}}
        except (ValueError,KeyError,TypeError,OSError): continue
    return None

def quality(x, dark):
    noise = np.maximum(dark.std(axis=0, ddof=1), 1)
    return (x-dark.mean(axis=0) > 5*noise) & (x < LIMIT) & (dark.max(axis=0)<LIMIT)

def analyse(x, dark, water):
    d = dark.mean(axis=0)
    r = water.mean(axis=0)-d
    s = x-d
    noise = np.maximum(dark.std(axis=0, ddof=1), 1)
    ok = (r > 5*noise) & (s > 5*noise) & (x < LIMIT) & (water.max(axis=0)<LIMIT) & (dark.max(axis=0)<LIMIT)
    t = np.full(x.shape, np.nan)
    np.divide(s, r, out=t, where=ok)
    a = -np.log10(t)
    return t, a, ok

def main():
    import serial
    from serial.tools import list_ports
    parser=argparse.ArgumentParser()
    parser.add_argument('--port')
    parser.add_argument('--frames',type=int,default=5)
    parser.add_argument('--fixed-y', action='store_true', help='Fix raw-count plot at 0 to --ymax')
    parser.add_argument('--ymax', type=float, default=None, help='Raw-count upper limit; implies fixed Y mode (default with --fixed-y: 10000)')
    parser.add_argument('--fresh-calibration',action='store_true',help='Start without reusing saved dark/water references')
    args=parser.parse_args()
    if args.frames < 2: parser.error('frames must be >=2')
    if args.ymax is not None and (not np.isfinite(args.ymax) or args.ymax <= 0):
        parser.error('--ymax must be a finite positive number')
    fixed_y = args.fixed_y or args.ymax is not None
    ymax = args.ymax if args.ymax is not None else 10000.0
    port=args.port
    if not port:
        ports=list(list_ports.comports())
        for p in ports: print(p.device,p.description)
        port=input('Arduino COM port: ').strip()
    session=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    folder=DATA/session[:8]/session
    folder.mkdir(parents=True)
    dark=water=None
    dark_id=water_id=''
    saved=None if args.fresh_calibration else load_references(DATA)
    index=0
    plt.ion()
    fig, axes=plt.subplots(2,1,figsize=(9,7))
    def raw_axis(values=None):
        axes[0].set_xlim(390,870)
        axes[0].set_xticks(W)
        axes[0].tick_params(axis='x',labelrotation=45)
        axes[0].set_xlabel('Wavelength (nm)')
        if fixed_y:
            axes[0].set_ylim(0,ymax)
            note=f'Fixed Y: 0-{ymax:g} counts'
            if values is not None and np.any(np.asarray(values)>ymax):
                note+=' | Above display range (raw data preserved)'
            axes[0].text(.01,.97,note,va='top',transform=axes[0].transAxes,fontsize=8)
    raw_axis()
    with serial.Serial(port,115200,timeout=1) as ser, (folder/'frames.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f)
        writer.writerow(['capture_id','timestamp','kind','juice','concentration_pct','sample_id','reference_id','frame','arduino_ms','led','gain','atime','astep']+[f'raw_{w}' for w in W]+[f'T_{w}' for w in W]+[f'A_{w}' for w in W]+[f'valid_{w}' for w in W])
        fields=['capture_id','timestamp','kind','juice','concentration_pct','sample_id','reference_id','frame','arduino_ms','led','gain','atime','astep']+[f'raw_{w}' for w in W]+[f'T_{w}' for w in W]+[f'A_{w}' for w in W]+[f'valid_{w}' for w in W]
        reference_rows={}; reference_sources={}
        def save_references():
            if dark is None or water is None: return
            payload={'dark':reference_rows['dark'],'water':reference_rows['water'],'sources':reference_sources}
            content=json.dumps(payload,indent=2,allow_nan=False)
            (folder/'calibration.json').write_text(content,encoding='utf-8')
            cache=DATA/'calibration.json'; temp=cache.with_suffix('.tmp')
            temp.write_text(content,encoding='utf-8'); temp.replace(cache)
        if saved is not None:
            dark=reference_array(saved['dark'],'dark'); water=reference_array(saved['water'],'water')
            dark_id='R_DARK'; water_id='R_WATER'
            reference_sources=saved.get('sources',{})
            for kind,rid in [('dark',dark_id),('water',water_id)]:
                imported=[]
                for original in saved[kind]:
                    row=dict(original,capture_id=rid,reference_id=dark_id if kind=='dark' else dark_id+'+'+water_id)
                    imported.append(row); writer.writerow([row.get(k,'') for k in fields])
                reference_rows[kind]=imported
            f.flush(); save_references()
            print('Reusing measured calibration:',reference_sources)
            print('Reference timestamps:',saved['dark'][0]['timestamp'],saved['water'][0]['timestamp'])
        else:
            print('No saved calibration loaded. Raw capture remains available; calibrated preview needs dark and water.')
        time.sleep(2)
        def set_led(led):
            ser.reset_input_buffer(); ser.write(str(led).encode()); ser.flush()
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if ser.readline().decode(errors='replace').strip()==f'ACK,{led}': break
            else: raise RuntimeError('No LED acknowledgement; check firmware/port')
            cfg=ser.readline().decode(errors="replace").strip()
            if cfg != f"CFG,{GAIN},{ATIME},{ASTEP}": raise RuntimeError(f"Firmware configuration mismatch (got {cfg!r}, expected CFG,{GAIN},{ATIME},{ASTEP}): upload firmware/AS7343_Lab/AS7343_Lab.ino (V1.2)")
        def live_preview():
            if dark is None or water is None:
                print('Calibrated preview needs dark and water. Collect them once; they will be saved for later runs.')
                return
            stopped=False
            def stop(event):
                nonlocal stopped
                if event.key in ('q','escape'): stopped=True
            handler=fig.canvas.mpl_connect('key_press_event',stop)
            previous_position=axes[0].get_position().frozen()
            axes[1].set_visible(False)
            axes[0].set_position([.10,.17,.86,.72])
            reference_note=fig.text(.10,.025,'Dark / water calibrated | References: '+dark_id+' + '+water_id+' | Preview not recorded',fontsize=9)
            try:
                set_led(1)
                print('LED ON. Live preview (not saved). Click plot then press Q/Esc to return; Ctrl+C also returns.')
                axes[1].clear()
                axes[1].text(.5,.5,'Dark / water calibrated preview (not recorded)\nReferences: '+dark_id+' + '+water_id+'\n'+str(reference_sources),ha='center',wrap=True,transform=axes[1].transAxes,fontsize=8)
                discard=3
                deadline=time.monotonic()+15
                while not stopped and plt.fignum_exists(fig.number):
                    v=ser.readline().decode(errors='replace').strip().split(',')
                    plt.pause(.01)
                    if stopped: break
                    if time.monotonic()>deadline: raise RuntimeError('No valid live data for 15 seconds')
                    if len(v)!=15 or v[0]!='DATA': continue
                    try: nums=list(map(int,v[1:]))
                    except ValueError: continue
                    if nums[1]!=1 or any(n<0 or n>65535 for n in nums[2:]): continue
                    deadline=time.monotonic()+15
                    if discard: discard-=1; continue
                    t,_,ok=analyse(np.array([nums[2:]],dtype=float),dark,water)
                    values=t[0]*100
                    draw_colour_transmission(axes[0],values,ok[0],preview_ymax if fixed_y else None)
                    fig.canvas.draw_idle()
            except KeyboardInterrupt:
                print('Live preview stopped.')
            except RuntimeError as e:
                print(e)
            finally:
                fig.canvas.mpl_disconnect(handler)
                reference_note.remove()
                axes[1].set_visible(True)
                axes[0].set_position(previous_position)
                ser.write(b'0'); ser.flush()
                print('Preview ended; LED OFF.')
        def capture(led):
            set_led(led)
            rows=[]; stamps=[]; discard=3
            deadline=time.monotonic()+max(45,args.frames*5)
            while len(rows)<args.frames and time.monotonic()<deadline:
                v=ser.readline().decode(errors='replace').strip().split(',')
                if len(v)!=15 or v[0]!='DATA': continue
                try: nums=list(map(int,v[1:]))
                except ValueError: continue
                if nums[1]!=led or any(n<0 or n>65535 for n in nums[2:]): continue
                if discard: discard-=1; continue
                stamps.append(nums[0]); rows.append(nums[2:])
                axes[0].clear(); axes[0].plot(W,rows[-1],'o-'); axes[0].set(ylabel='Raw counts',title=f'Frame {len(rows)}/{args.frames}'); axes[0].grid(True,alpha=.25); raw_axis(rows[-1]); plt.pause(.001)
            if len(rows)!=args.frames: raise RuntimeError('Capture timeout; check connections')
            return np.array(rows,dtype=float),stamps
        try:
            preview_ymax=100.0
            while True:
                cmd=input('\n[d] Dark  [w] Water  [s] Sample  [y] Live / Y-axis mode  [q] Quit: ').strip().lower()
                if cmd=='q': break
                if cmd=='y':
                    setting=input('Transmission Y maximum (%) [Enter: 100], [a] auto: ').strip().lower()
                    if not setting:
                        fixed_y=True; preview_ymax=100.0
                    elif setting=='a':
                        fixed_y=False
                        axes[0].set_autoscaley_on(True); axes[0].relim(); axes[0].autoscale_view(scalex=False,scaley=True)
                    else:
                        try: new_max=float(setting)
                        except ValueError: print('Enter a positive number or a'); continue
                        if not np.isfinite(new_max) or new_max<=0: print('Enter a finite positive number'); continue
                        preview_ymax=new_max; fixed_y=True
                    for annotation in list(axes[0].texts): annotation.remove()
                    print(f'Transmission Y axis: 0-{preview_ymax:g}%' if fixed_y else 'Transmission Y axis: automatic')
                    fig.canvas.draw_idle(); plt.pause(.01)
                    live_preview()
                    if not plt.fignum_exists(fig.number): break
                    continue
                if cmd not in ('d','w','s'): continue
                juice=conc=sample=''
                if cmd=='s':
                    juice=input('Juice type: ').strip(); sample=input('Independent sample ID: ').strip()
                    try: conc=float(input('Juice concentration (0-100% v/v): '))
                    except ValueError: print('Invalid concentration'); continue
                    if not (0<=conc<=100) or not juice or not sample: print('Invalid metadata'); continue
                input('Insert '+('water cuvette' if cmd in ('d','w') else 'sample cuvette')+', close lid, press Enter: ')
                index+=1; cid=f'C{index:04d}'; led=int(cmd!='d')
                try: x,stamps=capture(led)
                except RuntimeError as e: print(e); continue
                if cmd=='d': dark=x; dark_id=cid
                elif cmd=='w': water=x; water_id=cid
                calibrated = dark is not None and water is not None
                if cmd=='d': ref=dark_id
                elif cmd=='w': ref=dark_id+'+'+water_id if calibrated else water_id
                else: ref=dark_id+'+'+water_id if calibrated else ''
                t=a=np.full(x.shape,np.nan); ok=np.zeros(x.shape,dtype=bool)
                if cmd=='s' and calibrated: t,a,ok=analyse(x,dark,water)
                elif cmd=='s': print('No complete dark/water reference: saving raw counts only (T/A=NaN, valid=0).')
                captured_rows=[]
                for i,row in enumerate(x):
                    values=[cid,datetime.now().isoformat(timespec='seconds'),{'d':'dark','w':'water','s':'sample'}[cmd],juice,conc,sample,ref,i+1,stamps[i],led,GAIN,ATIME,ASTEP]+row.astype(int).tolist()+t[i].tolist()+a[i].tolist()+ok[i].astype(int).tolist()
                    writer.writerow(values)
                    # Reference cache contains only raw data and acquisition metadata.
                    captured_rows.append(dict(zip(fields[:25],values[:25])))
                f.flush()
                if cmd in ('d','w'):
                    kind='dark' if cmd=='d' else 'water'
                    reference_rows[kind]=captured_rows; reference_sources[kind]=str(folder/'frames.csv')
                    save_references()
                axes[0].clear(); axes[0].errorbar(W,x.mean(0),yerr=x.std(0,ddof=1),fmt='o-'); axes[0].set(ylabel='Raw counts',title=cid+' mean +/- SD'); axes[0].grid(True,alpha=.25)
                raw_axis(x.max(0))
                axes[1].clear(); axes[1].set(xlabel='Wavelength (nm)',ylabel='Absorbance')
                good=None
                if cmd=='s' and calibrated:
                    # Only show channels valid in every frame; retain individual flags in CSV.
                    good=ok.all(0)
                    mean=np.full(len(W),np.nan); sd=mean.copy()
                    mean[good]=a[:,good].mean(0); sd[good]=a[:,good].std(0,ddof=1)
                    axes[1].errorbar(W,mean,yerr=sd,fmt='o-',label='Valid absorbance')
                    axes[1].plot(W[~good],np.full((~good).sum(),.05),'rx',transform=axes[1].get_xaxis_transform(),label='Invalid (not absorbance values)')
                    axes[1].legend(loc='best'); print('Invalid channels:',W[~good].tolist())
                elif cmd=='s':
                    axes[1].text(.5,.5,'Raw only: collect dark and water to enable absorbance',ha='center',transform=axes[1].transAxes)
                elif cmd=='w':
                    if dark is not None: good=quality(x,dark).all(0)
                    axes[1].text(.5,.5,'Water reference: absorbance not applicable',ha='center',transform=axes[1].transAxes)
                else:
                    good=None
                    axes[1].text(.5,.5,'Dark reference: absorbance not applicable',ha='center',transform=axes[1].transAxes)
                axes[1].set_xlim(390,870); axes[1].grid(True,alpha=.25)
                if good is not None:
                    print(f'Valid channels: {good.sum()}/{len(W)}')
                    print('Wavelength | mean raw | SD | status')
                    for w,m,sd_,g in zip(W,x.mean(0),x.std(0,ddof=1),good):
                        print(f'{w:4d} nm | {m:9.2f} | {sd_:7.2f} | '+('OK' if g else 'INVALID'))
                print('Near-ceiling channels:',W[(x>=LIMIT).any(0)].tolist()); print('Saved',cid, 'to',folder)
                print('Active references: dark='+ (dark_id or 'none')+', water='+ (water_id or 'none'))
                fig.tight_layout(); fig.savefig(folder/f'{cid}.png'); plt.pause(.01)
        finally:
            ser.write(b'0')
    plt.close(fig)

if __name__=='__main__': main()
