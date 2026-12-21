import subprocess, shutil, glob, time, threading, collections, os
from pathlib import Path

def read(*args):
    try:
        return subprocess.check_output(args,stderr=subprocess.DEVNULL,timeout=2,text=True,env=dict(os.environ,LC_ALL='C')).strip()
    except (OSError,subprocess.SubprocessError):
        return ''

def value(pattern,default=''):
    for path in glob.glob(pattern):
        try: return Path(path).read_text().strip()
        except OSError: pass
    return default

# Keep AC detection separate from battery status: a connected adapter can
# supply the computer while the battery is idle or still discharging.
class Battery:
    def __init__(self,root=Path('/sys/class/power_supply')):
        self.root=root
        self.next_scan=0
        self.cell=None
        self.inputs=[]
        self.previous=self.rate_unit=None
        self.rates=collections.deque(maxlen=20)
        self.watts=self.wear=self.full=self.design=self.minutes=self.cycles=None

    def sample(self):
        now=time.monotonic()
        if now>=self.next_scan:
            self.next_scan=now+15
            supplies=sorted(self.root.glob('*'))
            self.cell=next((p for p in supplies if value(str(p/'type'))=='Battery'
                and value(str(p/'scope'))!='Device' and value(str(p/'present'),'1')!='0'),None)
            self.inputs=[str(p/'online') for p in supplies if (p/'online').exists()
                         and value(str(p/'scope'))!='Device']
        readings=[value(path) for path in self.inputs]
        plugged='1' in readings
        if not self.cell:
            self.watts=self.wear=self.full=self.design=self.minutes=self.cycles=None
            self.previous=None
            return 'ac',None,None
        # Read the kernel's single snapshot instead of spawning upower or
        # opening a separate file for each field every second.
        try:
            fields=dict(line[13:].split('=',1) for line in (self.cell/'uevent').read_text().splitlines()
                        if line.startswith('POWER_SUPPLY_') and '=' in line)
        except OSError:fields={}
        def field(name):
            if fields:return fields.get(name.upper(),'')
            return value(str(self.cell/name))
        def number(name):
            try:return int(field(name))
            except ValueError:return None
        percent=number('capacity')
        status=field('status')
        if not plugged and '0' in readings:state='battery'
        elif status=='Full':state='full'
        elif status=='Charging':state='charging'
        elif status=='Discharging':state='draining' if plugged else 'battery'
        elif plugged:state='paused' if status=='Not charging' else 'unknown'
        else:state='unknown'
        voltage=number('voltage_now')
        current=abs(number('current_now') or 0)
        power=abs(number('power_now') or 0)
        if not power and voltage:power=voltage*current/1e6
        if not current and voltage:current=power*1e6/voltage
        self.watts=round(power/1e6,1) if power else None
        self.cycles=number('cycle_count')
        self.wear=self.full=self.design=self.minutes=None
        charging=state=='charging'
        if state!=self.previous:
            self.previous=state
            self.rates.clear()
        for unit,rate,scale,label in [('energy',power,1e6,'Wh'),('charge',current,1000,'mAh')]:
            full=number(unit+'_full')
            design=number(unit+'_full_design')
            remaining=number(unit+'_now')
            if not full or full<0:continue
            if self.full is None or (self.wear is None and design and design>0):
                self.full=full/scale
                self.unit=label
                if design and design>0:
                    self.design=design/scale
                    self.wear=max(0,100*(1-full/design))
            if self.minutes is not None or state not in ('charging','battery','draining'):continue
            if not rate or remaining is None or remaining<0:continue
            if self.rate_unit!=unit:
                self.rates.clear()
                self.rate_unit=unit
            self.rates.append(rate)
            amount=full-remaining if charging else remaining
            if amount>0:self.minutes=max(1,round(60*amount*len(self.rates)/sum(self.rates)))
        if state in ('charging','battery','draining'):
            seconds=number('time_to_full_now' if charging else 'time_to_empty_now')
            if seconds and 0<seconds<604800:self.minutes=max(1,round(seconds/60))
        return state,percent,self.watts if charging else None

data={}
history=[collections.deque(maxlen=45) for i in range(3)]
def monitor():
    old=idle=0
    next_gpu=0
    gpu=['']
    while True:
        try:
            ticks=list(map(int,value('/proc/stat').splitlines()[0].split()[1:9]))
            total=sum(ticks)
            cpu=round(100*(1-(ticks[3]-idle)/max(1,total-old)))
            old,idle=total,ticks[3]
            mem={l.split()[0]:int(l.split()[1]) for l in value('/proc/meminfo').splitlines()}
            data['swap']=((mem['SwapTotal:']-mem['SwapFree:'])/1048576,mem['SwapTotal:']/1048576)
            ram=round(100*(1-mem['MemAvailable:']/mem['MemTotal:']))
            if data.get('discrete','').endswith('ngủ'):
                gpu=['']
                next_gpu=0
            elif time.monotonic()>=next_gpu:
                gpu=rtx_reading()
                next_gpu=time.monotonic()+(5 if data.get('on_battery') or data.get('hidden') else 2)
            temp=next((int(value(str(f.with_name('temp')),'0'))//1000 for f in Path('/sys/class/thermal').glob('thermal_zone*/type') if value(str(f))=='x86_pkg_temp'),0)
            usage=int(gpu[0]) if gpu[0].isdigit() else data.get('busy')
            data['gpu_label']='RTX' if usage is not None else 'RTX'
            nums=[cpu,usage,ram]
            for h,n in zip(history,nums): h.append(n or 0)
            sampled=time.monotonic()
            volume=read('pactl','get-sink-volume','@DEFAULT_SINK@').split('%')[0].split()
            bright=read(*power,brightness+'GetPercentage').split(' ')[-1].rstrip(',)')
            maximum='100'
            music,playing,art=player()
            fans=[value(str(f)) for f in sorted(Path('/sys/class/hwmon').glob('hwmon*/fan*_input'))]
            profile=read('powerprofilesctl','get')
            data.update(level_sample=sampled,nums=nums,temp=temp or '—',gpu_temp=gpu[1].strip() if len(gpu)>1 and gpu[1].strip().isdigit() else '—',fans=[v for v in fans if v.isdigit()][:2],
              wifi=read('nmcli','radio','wifi')=='enabled',bt='Powered: yes' in read('bluetoothctl','show'),
              volume=int(volume[-1]) if volume and volume[-1].isdigit() else None,
              bright=round(100*int(bright)/int(maximum)) if bright and maximum and int(maximum) else None,
              music=music,cover=load_cover(art,music),
              playing=playing,profile=profile,save=profile=='power-saver')
        except (ValueError,IndexError,KeyError,ZeroDivisionError): pass
        time.sleep(1)

def weather():
    while True:
        result=read('curl','-fsS','https://wttr.in/Ho+Chi+Minh?format=%t')
        if '°' in result: data['weather']=result[:8].replace('+','')
        time.sleep(1800)

def start():
    for f in (gpu_monitor,monitor,weather,waveform): threading.Thread(target=f,daemon=True).start()

def player(command=None,seek=None):
    import dbus
    bus=dbus.SessionBus(private=True)
    try:
        names=[name for name in bus.list_names() if name.startswith('org.mpris.MediaPlayer2.')]
        for name in names:
            obj=bus.get_object(name,'/org/mpris/MediaPlayer2')
            iface='org.mpris.MediaPlayer2.Player'
            props=dbus.Interface(obj,'org.freedesktop.DBus.Properties').GetAll(iface,timeout=1)
            if props.get('PlaybackStatus')=='Playing' or name==names[-1]:
                meta=props.get('Metadata',{})
                track=(str(name),str(meta.get('mpris:trackid','')),str(meta.get('xesam:title','')))
                length=int(meta.get('mpris:length',0))
                position=int(props.get('Position',0))
                if seek is not None:
                    if track!=seek[0] or not props.get('CanSeek') or length<=0:
                        raise RuntimeError('Không thể tua mục này')
                    target=min(length-1,max(0,int(seek[1]*length)))
                    interface=dbus.Interface(obj,iface)
                    if track[1] and not track[1].endswith('/NoTrack'):
                        interface.SetPosition(dbus.ObjectPath(track[1]),dbus.Int64(target),timeout=2)
                    else:
                        interface.Seek(dbus.Int64(target-position),timeout=2)
                    position=target
                if command:
                    getattr(dbus.Interface(obj,iface),command)(timeout=2)
                if not command:
                    data['timeline']=(track,position,length,time.monotonic(),float(props.get('Rate',1)) if props.get('PlaybackStatus')=='Playing' else 0,bool(props.get('CanSeek')))
                return str(meta.get('xesam:title',''))+'|'+', '.join(meta.get('xesam:artist',[])),props.get('PlaybackStatus')=='Playing',str(meta.get('mpris:artUrl',''))
    except dbus.DBusException:
        if command or seek is not None:raise
    finally:bus.close()
    data.pop('timeline',None)
    if command or seek is not None:raise RuntimeError('Chưa có trình phát')
    return '',False,''
power=['gdbus','call','--session','--dest','org.cinnamon.SettingsDaemon.Power','--object-path','/org/cinnamon/SettingsDaemon/Power','--method']
brightness='org.cinnamon.SettingsDaemon.Power.Screen.'

def rtx_reading():
    if not Path('/proc/driver/nvidia/version').exists():return ['']
    rows=read('nvidia-smi','--query-gpu=name,utilization.gpu,temperature.gpu','--format=csv,noheader,nounits')
    for row in rows.splitlines():
        fields=[v.strip() for v in row.split(',')]
        if len(fields)==3 and 'RTX 3050' in fields[0]:
            return fields[1:]
    return ['']

def gpu_monitor():
    while True:
        for device in Path('/sys/bus/pci/devices').glob('*'):
            if value(str(device/'vendor'))!='0x10de' or value(str(device/'device')) not in ('0x25ec','0x25ac'):continue
            status=value(str(device/'power/runtime_status'))
            data['discrete']='RTX 3050'+(' • ngủ' if status=='suspended' else ' • '+(status or '—'))
            busy=value(str(device/'gpu_busy_percent'))
            data['busy']=int(busy) if busy.isdigit() else None
        time.sleep(3)


# Runs on the telemetry worker, never in the GTK paint callback.
_art_cache=(None,None,0)
def load_cover(uri,track):
    global _art_cache
    from urllib.parse import urlsplit,unquote
    import gi
    gi.require_version('GdkPixbuf','2.0')
    from gi.repository import GdkPixbuf,GLib
    if not uri:
        _art_cache=(None,None,0)
        return None
    key=(uri,track)
    try:
        parts=urlsplit(uri)
        if parts.scheme=='file' and parts.netloc in ('','localhost'):
            path=Path(unquote(parts.path))
            info=path.stat()
            if not path.is_file() or info.st_size>8388608:return None
            key+=(info.st_mtime_ns,info.st_ino)
        elif parts.scheme!='https':return None
        if key==_art_cache[0] and (_art_cache[1] is not None or time.monotonic()<_art_cache[2]):
            return _art_cache[1]
        if parts.scheme=='file':
            raw=path.read_bytes()
        else:
            raw=subprocess.check_output(['curl','-q','-fsSL','--proto','=https','--max-time','3','--max-filesize','8388608','--',uri],timeout=4,stderr=subprocess.DEVNULL)
        loader=GdkPixbuf.PixbufLoader.new()
        def resize(loader,w,h):
            ratio=min(1,256/max(1,w,h))
            loader.set_size(max(1,round(w*ratio)),max(1,round(h*ratio)))
        loader.connect('size-prepared',resize)
        loader.write(raw)
        loader.close()
        image=loader.get_pixbuf()
    except (ValueError,OSError,GLib.Error,subprocess.SubprocessError):
        image=None
    _art_cache=(key,image,time.monotonic()+12)
    return image

def waveform():
    """Measure output peaks in memory. No microphone or audio files."""
    import array,math,select,json
    bars=collections.deque([0.0]*32,maxlen=32)
    while True:
        proc=None
        try:
            if data.get('playing') and not data.get('gaming') and not data.get('hidden'):
                sink=read('pactl','get-default-sink')
                if not sink:continue
                args=['parec','--raw','--format=s16le','--rate=16000','--channels=1','--latency-msec=45','--device='+sink+'.monitor','--client-name=NOVA Visualizer']
                inputs=json.loads(read('pactl','-f','json','list','sink-inputs') or '[]')
                active=[i for i in inputs if not i.get('corked') and 'chrom' in i.get('properties',{}).get('application.name','').lower()]
                if len(active)==1 and 'chrom' in data.get('timeline',(('','', ''),))[0][0]:
                    args.append('--monitor-stream='+str(active[0]['index']))
                proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,bufsize=0)
                check=time.monotonic()+3
                stream=b''
                while data.get('playing') and not data.get('gaming') and not data.get('hidden') and proc.poll() is None:
                    if time.monotonic()>check:
                        if read('pactl','get-default-sink')!=sink:break
                        check=time.monotonic()+3
                    if not select.select([proc.stdout],[],[],.5)[0]:break
                    chunk=proc.stdout.read(4096)
                    if not chunk:break
                    stream+=chunk
                    while len(stream)>=1024:
                        samples=array.array('h',stream[:1024]);stream=stream[1024:]
                        rms=math.sqrt(sum(x*x for x in samples)/len(samples))
                        bars.append(max(0,min(1,(20*math.log10(max(1,rms)/32768)+55)/48)))
                        data['wave']=tuple(bars)
        except (OSError,ValueError,KeyError):pass
        finally:
            if proc:
                proc.terminate()
                try:proc.wait(1)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
            bars=collections.deque([0.0]*32,maxlen=32)
            data['wave']=tuple(bars)
            time.sleep(.4)

# On Dell G15 the Alienware WMI driver maps performance to Game Shift.
def game_shift_supported():
    return (value('/sys/class/dmi/id/product_name').startswith('Dell G15')
            and any(value(str(f))=='alienware-wmi' for f in Path('/sys/class/platform-profile').glob('*/name'))
            and 'performance' in value('/sys/firmware/acpi/platform_profile_choices').split())

def change_profile(request):
    """Serialize both displays and keep the last non-G profile for this login."""
    import fcntl
    normal=('balanced','power-saver')
    runtime=Path(os.environ.get('XDG_RUNTIME_DIR',f'/run/user/{os.getuid()}'))
    with (runtime/'nova-fan-profile').open('a+') as state:
        fcntl.flock(state,fcntl.LOCK_EX)
        current=read('powerprofilesctl','get')
        if current not in (*normal,'performance'):raise RuntimeError('Không đọc được chế độ quạt')
        state.seek(0)
        previous=state.read().strip()
        if request=='g-max':
            if not game_shift_supported():raise RuntimeError('Máy không hỗ trợ Game Shift')
            request=(previous if previous in normal else 'balanced') if current=='performance' else 'performance'
        if request not in (*normal,'performance'):raise ValueError(request)
        if request!=current:
            subprocess.run(['powerprofilesctl','set',request],check=True,timeout=5)
            if read('powerprofilesctl','get')!=request:raise RuntimeError('Không đổi được chế độ quạt')
            state.seek(0);state.truncate()
            state.write(current if request=='performance' else request)
            state.flush()
        data.update(profile=request,save=request=='power-saver')
        return request
