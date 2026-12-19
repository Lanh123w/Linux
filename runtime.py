"""Session-only preferences, reversible game policy and screen lock artwork."""
import json,os,time,subprocess,re
from pathlib import Path
from gi.repository import Gio,GLib
from system_info import read,change_profile,game_shift_supported

wm='org.cinnamon.desktop.keybindings.wm'
lock='org.cinnamon.desktop.screensaver'
notify='org.cinnamon.desktop.notifications'
desktop='org.cinnamon.desktop.background'
motion_id='nova-motion@nova'

def desired(root=None):
    options={wm:{},lock:{'show-clock':True,'allow-media-control':True,'show-info-panel':True,
             'show-album-art':True,'use-custom-format':True,'font-time':'DejaVu Sans Bold 92',
             'font-date':'DejaVu Sans 18','time-format':'<span foreground="#94ECFF">%H</span>∶<span foreground="#CCA0FF">%M</span>',
             'date-format':'N O V A     /     %A    %d · %m · %Y'},
             'org.cinnamon':{'desktop-effects-minimize':'traditional'}}
    for key,binding in [('switch-windows','<Super>Tab'),('switch-windows-backward','<Shift><Super>Tab')]:
        keys=list(Gio.Settings.new(wm).get_strv(key))
        options[wm][key]=keys if binding in keys else keys+[binding]
    if root:
        if Path('/usr/share/cinnamon/extensions',motion_id,'extension.js').is_file():
            cinnamon=Gio.Settings.new('org.cinnamon')
            enabled=list(cinnamon.get_strv('enabled-extensions'))
            if motion_id not in enabled and '!'+motion_id not in enabled:
                options['org.cinnamon']['enabled-extensions']=enabled+[motion_id]
            options['org.cinnamon'].update({'desktop-effects-map':'traditional',
                'desktop-effects':True,'desktop-effects-workspace':True,
                'show-tile-hud':True,'show-snap-osd':True})
            options['org.cinnamon.muffin']={'edge-tiling':True}
        if Path('/usr/share/themes/NOVA-Prism/gtk-3.0/gtk.css').is_file():
            options['org.cinnamon.desktop.interface']={
                'gtk-theme':'NOVA-Prism','icon-theme':'NOVA-Prism','cursor-theme':'NOVA-Neon'}
            options['org.cinnamon.sounds']={name+'-file':'/usr/share/sounds/NOVA-Prism/'+name+'.wav'
                for name in ('login','notification','logout')}
        # Own only Super+Space while NOVA is active. Restore both old bindings on exit.
        parent='org.cinnamon.desktop.keybindings'
        custom='org.cinnamon.desktop.keybindings.custom-keybinding'
        keys=list(Gio.Settings.new(parent).get_strv('custom-list'))
        path='/org/cinnamon/desktop/keybindings/custom-keybindings/novaInput/'
        binding=Gio.Settings.new_with_path(custom,path)
        if not binding.get_string('command') or binding.get_string('name')=='NOVA • VI / EN':
            import shlex
            binding.set_string('name','NOVA • VI / EN')
            binding.set_string('command','/usr/bin/python3 -B '+shlex.quote(str(root/'input_mode.py')))
            binding.set_strv('binding',['<Super>space'])
            if 'novaInput' not in keys:options[parent]={'custom-list':keys+['novaInput']}
            for schema,key in [(wm,'switch-input-source'),('org.freedesktop.ibus.general.hotkey','triggers')]:
                options.setdefault(schema,{})[key]=[v for v in Gio.Settings.new(schema).get_strv(key) if v.lower()!='<super>space']
    return options

def patch(options):
    changes=[]
    for schema,values in options.items():
        obj=Gio.Settings.new(schema)
        for key,value in values.items():
            old=obj.get_value(key).unpack()
            if old!=value:changes.append([schema,key,old,value])
    return changes

def apply(changes,undo=False):
    for schema,key,old,new in changes:
        obj=Gio.Settings.new(schema)
        val=obj.get_value(key)
        if undo and key=='enabled-extensions' and motion_id not in old:
            # Keep unrelated extensions installed or removed while NOVA was running.
            obj.set_strv(key,[v for v in val.unpack() if v!=motion_id])
        elif val.unpack()==(new if undo else old):
            obj.set_value(key,GLib.Variant(val.get_type_string(),old if undo else new))
    Gio.Settings.sync()

def game_process(pid,extra=()):
    if not pid:return False
    proc=Path('/proc')/str(pid)
    try:
        name=(proc/'comm').read_text().strip().casefold()
        if name in {'steam','steamwebhelper','steam-runtime-l','lutris','heroic','gamescope-wl'}:return False
        if name in {'gamescope','supertuxkart','xonotic','minetest','openarena','0ad','warzone2100',*extra}:return True
        return any((key.startswith((b'SteamAppId=',b'SteamGameId=')) and key.partition(b'=')[2] not in (b'',b'0')) or
                   key.startswith((b'LUTRIS_GAME_UUID=',b'HEROIC_GAME_APPNAME=')) for key in (proc/'environ').read_bytes().split(b'\0'))
    except OSError:return False

class Game:
    def __init__(self,state):
        self.file=state/'game.json'
        self.active=False
        if self.file.exists():self.end()
    def begin(self,boost):
        changes=patch({notify:{'display-notifications':False},
                       'org.cinnamon':{'desktop-effects':False}})
        previous=read('powerprofilesctl','get') if boost and game_shift_supported() else ''
        tmp=self.file.with_suffix('.tmp')
        tmp.write_text(json.dumps([changes,previous]));tmp.replace(self.file)
        self.active=True
        apply(changes)
        if previous in ('balanced','power-saver'):
            try:change_profile('performance')
            except (RuntimeError,subprocess.SubprocessError):pass
    def end(self):
        self.active=False
        if not self.file.exists():return
        changes,previous=json.loads(self.file.read_text())
        apply(changes,True)
        if previous in ('balanced','power-saver') and read('powerprofilesctl','get')=='performance':
            try:change_profile(previous)
            except (RuntimeError,subprocess.SubprocessError):return
        self.file.unlink(missing_ok=True)

class ScreenArt:
    def __init__(self,root,wallpaper):
        self.bg=Gio.Settings.new(desktop)
        self.frames=sorted((root/'lock-art').glob('*.jpg'))
        self.base=wallpaper
        self.bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
        self.active=False;self.index=-1;self.next=0
    def poll(self):
        try:
            active=self.bus.call_sync('org.cinnamon.ScreenSaver','/org/cinnamon/ScreenSaver',
                'org.cinnamon.ScreenSaver','GetActive',None,None,Gio.DBusCallFlags.NO_AUTO_START,500,None).unpack()[0]
        except GLib.Error:return
        now=time.monotonic()
        if not active:
            if self.active:self.reset()
            return
        if now<self.next or not self.frames:return
        self.active=True;self.next=now+2.6
        self.index=min(self.index+1,len(self.frames)-1)
        if self.bg.get_string('picture-uri') in [self.base]+[p.as_uri() for p in self.frames]:
            self.bg.set_string('picture-uri',self.frames[self.index].as_uri())
    def reset(self):
        if self.bg.get_string('picture-uri') in [p.as_uri() for p in self.frames]:
            self.bg.set_string('picture-uri',self.base)
        self.active=False;self.index=-1;self.next=0

def trim_unused():
    """Return free glibc arena pages without discarding live Python objects."""
    import ctypes
    try:
        ctypes.CDLL(None).malloc_trim(0)
    except (AttributeError,OSError):
        pass

def pageout_pixels(surface):
    """Linux MADV_PAGEOUT preserves pixels. Only advise pages wholly inside the buffer."""
    import ctypes,mmap
    try:
        data=surface.get_data()
        addr=ctypes.addressof(ctypes.c_char.from_buffer(data))
        page=mmap.PAGESIZE
        start=(addr+page-1)//page*page
        end=(addr+len(data))//page*page
        if end<=start:return False
        return ctypes.CDLL(None).madvise(ctypes.c_void_p(start),ctypes.c_size_t(end-start),
                                         getattr(mmap,'MADV_PAGEOUT',21))==0
    except (AttributeError,OSError,TypeError,ValueError,BufferError):
        return False

class IdleMemory:
    def __init__(self):
        self.since=None
        self.last=float('-inf')
        self.done=False

    def due(self,idle,now):
        if not idle:
            self.since=None
            self.done=False
            return False
        if self.since is None:self.since=now
        if self.done or now-self.since<45 or now-self.last<600:return False
        self.last=now
        self.done=True
        return True

def swap_available():
    try:
        return any(line.startswith('SwapFree:') and int(line.split()[1])>65536
                   for line in Path('/proc/meminfo').read_text().splitlines())
    except (OSError,ValueError,IndexError):
        return False
