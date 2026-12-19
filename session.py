"""Manage Cinnamon panel state independently of the renderer."""
import runtime,input_mode
import os, sys, signal, subprocess, fcntl, json, time
from pathlib import Path
from gi.repository import Gio
root=Path(__file__).resolve().parent
state=Path(os.environ.get('XDG_STATE_HOME',Path.home()/'.local/state'))/'nova-os'
state.mkdir(mode=0o700,parents=True,exist_ok=True)
backup=state/'restore.json'
lock=open(state/'session.lock','a+')
settings=Gio.Settings.new('org.cinnamon')
key='panels-enabled'
background=Gio.Settings.new('org.cinnamon.desktop.background')
wallpaper=(root/'city.png').as_uri()
def parked_panel(panels):
    # Cinnamon skips disconnected displays but prompts on an empty list.
    # A fresh ID prevents it from moving an existing panel to a missing output.
    used={item.split(':',1)[0] for item in panels}
    ident=next(i for i in range(1,len(used)+2) if str(i) not in used)
    return f'{ident}:99:bottom'

def restore():
    if backup.exists():
        previous=json.loads(backup.read_text())
        parked=None
        if isinstance(previous,dict):
            parked=previous.get('parked')
            runtime.apply(previous.get('changes',[]),True)
            if background.get_string('picture-uri').startswith((root/'lock-art').as_uri()+'/'):
                background.set_string('picture-uri',previous.get('nova_bg',wallpaper))
            if settings.get_string('alttab-switcher-style')=='coverflow':
                settings.set_string('alttab-switcher-style',previous['style'])
                Gio.Settings.sync()
            if 'old_bg' in previous and background.get_string('picture-uri')==previous.get('nova_bg'):
                background.set_string('picture-uri',previous['old_bg'])
                Gio.Settings.sync()
            previous=previous['panels']
        current=list(settings.get_strv(key))
        if parked and parked in current:
            previous=[entry for entry in current if entry!=parked] or previous
        if not current or (parked and parked in current):
            if not settings.set_strv(key,previous): raise RuntimeError('Không thể khôi phục panel')
            Gio.Settings.sync()
        backup.unlink()
def install():
    menu=Path.home()/'.local/share/applications'
    desktop=Path(subprocess.check_output(['xdg-user-dir','DESKTOP'],text=True).strip())
    menu.mkdir(parents=True,exist_ok=True)
    for folder in [menu,desktop]:
        if not folder.is_dir() or folder==Path.home():continue
        path=folder/'nova-os-switch.desktop'
        if path.exists() and 'X-Nova-Switch=true' not in path.read_text():continue
        path.write_text(f"""[Desktop Entry]
Type=Application
Name=NOVA OS ↔ Cinnamon
Comment=Chuyển giao diện desktop
Icon={root}/nova.svg
Exec=/bin/bash "{root}/start.sh"
Terminal=false
Categories=Utility;
X-Nova-Switch=true
""")
        path.chmod(0o755)
        if folder==desktop:subprocess.run(['gio','set',str(path),'metadata::trusted','true'])
if '--install' in sys.argv:install();sys.exit()
if os.getenv('XDG_SESSION_TYPE')!='x11' or 'cinnamon' not in os.getenv('XDG_CURRENT_DESKTOP','').lower():
    sys.exit('Cần đăng nhập Cinnamon X11')
stop=state/'stop'
try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:
    if '--login' not in sys.argv:stop.touch()
    sys.exit()
stop.unlink(missing_ok=True)
reconfigure=state/'reconfigure'
reconfigure.unlink(missing_ok=True)
restore()
if '--restore' in sys.argv:sys.exit()
def quit_signal(*args):stop.touch()
for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,quit_signal)
import gi
gi.require_version('Gdk','3.0')
from gi.repository import Gdk
display=Gdk.Display.get_default()
children=[]
signals=[]
keyboard=input_mode.Keyboard()
game=runtime.Game(state)
art=runtime.ScreenArt(root,wallpaper)
with open(state/'renderer.log','w') as log:
    try:
        try:preferred=json.loads((Path.home()/'.config/nova-os/settings.json').read_text()).get('primary_output')
        except (OSError,ValueError):preferred=None
        monitors=[display.get_monitor(i) for i in range(display.get_n_monitors())]
        main=next((m for m in monitors if preferred and m.get_model()==preferred),
                  display.get_primary_monitor() or monitors[0])
        main_rect=main.get_geometry()
        # One GTK loop and one wallpaper surface for every physical display.
        outputs={}
        for i,m in enumerate(monitors):
            rect=m.get_geometry()
            outputs.setdefault((rect.x,rect.y),i)
        primary=outputs.pop((main_rect.x,main_rect.y))
        indices=[primary,*outputs.values()]
        for i in indices:
            ready=state/f'ready-{i}'
            ready.unlink(missing_ok=True)
            signals.append(ready)
        env=dict(os.environ,NOVA_MONITOR=str(primary),NOVA_READY=str(signals[0]),
                 NOVA_SECONDARY=json.dumps([(i,str(f)) for i,f in zip(indices[1:],signals[1:])]))
        args=[sys.executable,'-B',str(root/'nova.py'),'--shell']
        env.setdefault("MALLOC_ARENA_MAX","2")
        children.append(subprocess.Popen(args,env=env,stdout=log,stderr=log))
        deadline=time.monotonic()+15
        while not all(f.exists() for f in signals) and all(c.poll() is None for c in children) and time.monotonic()<deadline:time.sleep(.1)
        if not children or not all(f.exists() for f in signals):sys.exit('Không thể mở đủ màn hình NOVA')
        prev=list(settings.get_strv(key))
        parked=parked_panel(prev) if prev else None
        tmp=backup.with_suffix('.tmp')
        changes=runtime.patch(runtime.desired(root))
        original=os.environ.pop('NOVA_PREVIOUS_LOGIN_SOUND',None)
        if original and not any(row[1]=='login-file' for row in changes):
            from gi.repository import GLib
            try:
                old=GLib.Variant.parse(GLib.VariantType.new('s'),original,None,None).unpack()
                changes.append(['org.cinnamon.sounds','login-file',old,'/usr/share/sounds/NOVA-Prism/login.wav'])
            except GLib.Error:pass
        tmp.write_text(json.dumps(dict(panels=prev,parked=parked,changes=changes,old_bg=background.get_string('picture-uri'),nova_bg=wallpaper,style=settings.get_string('alttab-switcher-style'))));tmp.replace(backup)
        runtime.apply(changes)
        background.set_string('picture-uri',wallpaper)
        settings.set_string('alttab-switcher-style','coverflow')
        if parked and not settings.set_strv(key,[parked]):raise RuntimeError('Không thể tạm ẩn panel')
        Gio.Settings.sync()
        runtime.trim_unused()
        last=0
        while all(c.poll() is None for c in children) and not stop.exists():
            if time.monotonic()-last>=1:
                last=time.monotonic();art.poll()
                if not art.active:keyboard.sync()
                gaming=any((state/('playing-'+str(child.pid))).exists() for child in children)
                if gaming and not game.active:
                    try:cfg=json.loads((Path.home()/'.config/nova-os/settings.json').read_text())
                    except (OSError,ValueError):cfg={}
                    game.begin(cfg.get('auto_gmax',False))
                elif not gaming and game.active:game.end()
            time.sleep(.15)
    finally:
        for child in children:
            if child.poll() is None:child.terminate()
        for child in children:
            try:child.wait(3)
            except subprocess.TimeoutExpired:child.kill();child.wait()
        for child in children:(state/('playing-'+str(child.pid))).unlink(missing_ok=True)
        art.reset()
        game.end()
        restore()
        for f in signals:f.unlink(missing_ok=True)
if reconfigure.exists() and not stop.exists():
    time.sleep(1)
    if not stop.exists():
        os.execv(sys.executable,[sys.executable,'-B',str(root/'session.py'),'--login'])
