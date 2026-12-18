"""Run against the current Cinnamon X11 display. Does not toggle radios."""
import os
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import runpy,sys,time
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk, GLib
# Run the actual renderer in-process, without the session controller.
sys.argv=['nova.py']
code=Path(__file__).with_name('nova.py').read_text()
exec(compile(code.rsplit('Gtk.main()',1)[0],'nova.py','exec'))
pointer=SimpleNamespace(get_position=lambda:(None,geo.x+int(960*scale),geo.y+int(55*scale)))
for test_win in [window,*layers.values()]:
    test_win.set_accept_focus(False)
    test_win.input_shape_combine_region(cairo.Region())
def wait(seconds=.4):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        while Gtk.events_pending():Gtk.main_iteration_do(False)
        time.sleep(.01)
def event(x,y):
    return SimpleNamespace(x_root=geo.x+x*scale,y_root=geo.y+y*scale)
def tap(win,x,y):
    e=event(x,y);press(win,e);click(win,e);wait()
def test():
    global prefs
    with TemporaryDirectory() as directory:
        prefs=Path(directory)/'test.json'
        wait(3)
        print('geometry',window.get_position(),window.get_size(),layers['top'].get_position())
        assert regions[window] and regions[layers['top']]
        tap(layers['top'],850,20)
        assert layers['quick'].get_visible()
        print('quick',layers['quick'].get_position())
        tap(layers['quick'],1086,max(37,min(108,H-570))+70)
        assert prefs.exists()
        assert light==json.loads(prefs.read_text())['light']
        settings();wait()
        open_menu();wait()
        assert layers['wheel'].get_visible() and reveal==1
        print('wheel',layers['wheel'].get_position())
        current=idx
        scroll(window,SimpleNamespace(direction=Gdk.ScrollDirection.DOWN))
        assert idx==(current+1)%len(apps)
        for k in 'chrome':key(window,SimpleNamespace(keyval=ord(k)))
        assert query=='chrome' and filtered()
        key(window,SimpleNamespace(keyval=Gdk.KEY_Escape))
        wait()
        assert not opened and not reveal
        first=dock[0];x=600-(len(dock)-1)*27.5
        press(window,event(x,H-36));click(window,event(x+55,H-36))
        assert dock[1]==first
        print('catalog',len(apps),'dock',len(dock),'telemetry',d.get('nums'),d.get('temp'),d.get('bright'),d.get('volume'),d.get('weather'))
        assert d.get('nums') and d.get('bright')!=None and d.get('volume')!=None
        print('PASS')
test()
assert not any(fn==Gtk.main_quit for *_,fn in regions[layers['top']])
assert any(fn==Gtk.main_quit for *_,fn in regions[window])
settings();refresh();wait()

loop_done=[]
def leave():
    for x,y,w,h,fn in regions[layers['quick']]:
        if x<=1055<x+w and y<=max(37,min(108,H-570))+489<y+h:
            loop_done.append(fn==Gtk.main_quit)
            fn()
    return False
GLib.timeout_add(120,leave)
guard=GLib.timeout_add(1500,lambda:Gtk.main_quit() or False)
Gtk.main()
GLib.source_remove(guard)
assert loop_done==[True]
print('PASS Cinnamon button')
assert inbox.online
subprocess.run(['notify-send','NOVA Test','Kiểm tra thông báo'],check=True)
wait(.6)
assert any(x[2]=='NOVA Test' for x in inbox.items)
tap(layers['top'],910,17)
assert inbox.visible and not inbox.unread
for i in range(6):inbox.add('NOVA',str(i),'Test')
wait()
tap(layers['quick'],1020,max(37,min(108,H-570))+342)
assert inbox.page==1
count=len(inbox.items)
tap(layers['quick'],1160,max(37,min(108,H-570))+60)
assert len(inbox.items)==count-1
tap(layers['quick'],1110,max(37,min(108,H-570))+340)
assert not inbox.items
print('PASS notify, badge, pages, remove, clear')
assert d['nums'][1] is None or 0<=d['nums'][1]<=100
print('GPU',d['gpu_label'],d['nums'][1],d.get('discrete'))
# Verify system control routing without changing network or power states.
commands=[]
has_gmax=True
fan_control=lambda key:commands.append(('powerprofilesctl','set',key))
run=lambda *args:commands.append(args)
settings()
settings()
refresh();wait()
base=max(37,min(108,H-570))
for x,y in [(960,70),(1023,70),(1020,154),(1020,191),(1110,236)]:
    tap(layers['quick'],x,base+y)
assert [cmd[0] for cmd in commands]==['nmcli','bluetoothctl','gdbus','pactl','powerprofilesctl'],commands
print('PASS control routing (mock)')
assert any(fn==notifications for _,_,_,_,fn in regions[window])
assert any(fn==preferences for _,_,_,_,fn in regions[window])
assert int(round(d['swap'][1]))>=0
assert len(d.get('fans',[]))<=2
print('PASS pinned Quick Settings, preferences, swap and sensors')

# Intercept power requests before opening any dialog. Never send them to logind.
calls=[]
send_power=calls.append
def respond(response):
    for item in Gtk.Window.list_toplevels():
        if isinstance(item,Gtk.Dialog) and item.get_name()=='novaPower':
            item.response(response)
            return False
    return True
for i,(action,label,tint) in enumerate(power_items):
    for response in [Gtk.ResponseType.CANCEL,Gtk.ResponseType.OK]:
        calls.clear()
        GLib.timeout_add(100,respond,response)
        tap(window,973+i*82,base+441)
        assert calls==([action] if response==Gtk.ResponseType.OK else [])
print('PASS power dialogs, cancel and simulated confirm')

for i,profile in enumerate(['power-saver','balanced','performance']):
    tap(window,973+82*i,base+400)
    assert commands[-1]==('powerprofilesctl','set',profile)
print('PASS fan profile routes')

tap(window,1012,base+374)
assert commands[-1]==('powerprofilesctl','set','g-max')
print('PASS G MAX')
