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
exec(compile(code.rsplit("if __name__=='__main__':",1)[0],'nova.py','exec'))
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
    e=event(x,y)
    assert press(win,e)
    assert click(win,e)
    assert click(win,e)  # A repeated release must not trigger a second action.
    wait()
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
        # Simulate a slow display bus, with rapid motion and release off track.
        def test_levels():
            global write_level,external_display
            original,display=write_level,external_display
            calls=[]
            def delayed(key,v):
                calls.append((key,v))
                time.sleep(.08)
            try:
                write_level=delayed
                external_display=SimpleNamespace(name='DP-test',level=58,bus=None)
                pane=layers['quick']
                pane.queue_draw()
                wait(.25)
                for key in ('bright','external','volume'):
                    a,b,l,h,_=next(r for r in regions[pane] if r[-1]==key)
                    def point(frac):return event(a+l*frac,b+h/2)
                    press(pane,point(.4))
                    assert slider_level(key,0)==40
                    for n in range(100):motion(pane,point(n/100))
                    assert slider_level(key,0)==99
                    click(pane,point(1.2))
                    assert targets[key]==100 and sliding is None
                    wait(.5)
                    assert [v for k,v in calls if k==key]==[40,100],calls
                    assert key not in busy_levels
                print('PASS instant press, drag, coalesced writes and bounded release')
            finally:
                write_level,external_display=original,display
                targets.clear();confirmed.clear()
        test_levels()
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
        scroll(window,SimpleNamespace(direction=Gdk.ScrollDirection.UP))
        assert idx==current
        for dy,expected in [(.4,0),(.4,1),(0,1),(-.8,0)]:
            scroll_event=Gdk.Event.new(Gdk.EventType.SCROLL)
            scroll_event.direction=Gdk.ScrollDirection.SMOOTH
            scroll_event.delta_y=dy
            scroll(window,scroll_event)
            assert idx==(current+expected)%len(apps)
        for k in 'chrome':key(window,SimpleNamespace(keyval=ord(k)))
        assert query=='chrome' and filtered()
        key(window,SimpleNamespace(keyval=Gdk.KEY_Escape))
        wait()
        assert not opened and not reveal
        first=dock[0];count=len(dock)+len(minimized_windows());x=600-(count-1)*dock_spacing(count)/2
        press(window,event(x,H-36));click(window,event(x+dock_spacing(count),H-36))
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
wifi_networks=lambda:commands.append(('cinnamon-settings','network'))
bluetooth_devices=lambda:commands.append(('blueman-manager',))
has_gmax=True
fan_control=lambda key:commands.append(('powerprofilesctl','set',key))
run=lambda *args:commands.append(args)
write_level=lambda key,v:commands.append((key,v))
settings()
settings()
refresh();wait()
base=max(37,min(108,H-570))
for x,y in [(960,70),(1023,70),(1020,154),(1020,191),(1110,236)]:
    tap(layers['quick'],x,base+y)
assert [cmd[0] for cmd in commands]==['cinnamon-settings','blueman-manager','bright','volume','powerprofilesctl'],commands
assert commands[0]==('cinnamon-settings','network')
right=event(960,base+70)
right.button=3
press(layers['quick'],right)
click(layers['quick'],right)
click(layers['quick'],right)
assert len(commands)==6 and commands[-1]==('nmcli','radio','wifi','off' if d.get('wifi') else 'on')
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

# A modal dialog must close once, even if GTK repeats the release.
for xpos,title in [(470,'NOVA • Tìm nhanh'),(60,'NOVA • Cá nhân hóa')]:
    opened_titles=[]
    def dismiss_test_dialog():
        for item in Gtk.Window.list_toplevels():
            if isinstance(item,Gtk.Dialog) and item.get_visible():
                opened_titles.append(item.get_title())
                item.response(Gtk.ResponseType.CANCEL)
        return True
    timer=GLib.timeout_add(120,dismiss_test_dialog)
    top=layers['top']
    for kind,signal in [(Gdk.EventType.BUTTON_PRESS,'button-press-event'),
                        (Gdk.EventType.BUTTON_RELEASE,'button-release-event'),
                        (Gdk.EventType.BUTTON_RELEASE,'button-release-event')]:
        ev=Gdk.Event.new(kind)
        ev.button=1
        ev.x_root=geo.x+xpos*scale
        ev.y_root=geo.y+17*scale
        assert top.emit(signal,ev)
    GLib.source_remove(timer)
    assert opened_titles==[title],opened_titles
    print('PASS single dialog',title)
