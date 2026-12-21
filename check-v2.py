"""Offline regression checks. Does not change the session, radios or keyboard."""
import tempfile,os,time
from pathlib import Path
from unittest.mock import patch
import gi,cairo
gi.require_version('Gtk','3.0')
gi.require_version('GdkPixbuf','2.0')
gi.require_version('Gdk','3.0')
from gi.repository import GLib,GdkPixbuf
import input_mode,connections,aurora,runtime,effects

with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)
    with patch.object(input_mode,'flag',path/'en'),patch.object(GLib,'get_user_runtime_dir',return_value=tmp):
        name='xkb:us::eng'
        def command(*args):
            global name
            if len(args)==3:name=args[2]
            return name
        with patch.object(input_mode,'read',command):
            keyboard=input_mode.Keyboard()
            keyboard.engine=lambda:name
            keyboard.sync()
            assert name=='Unikey'
            input_mode.toggle();keyboard.sync()
            assert keyboard.status.read_text()=='xkb:us::eng'
            input_mode.toggle();keyboard.sync()
            assert name=='Unikey'
            name='xkb:us::eng'
            keyboard.sync()
            assert name=='Unikey'
    print('PASS input recovery and explicit EN')
    with patch.object(runtime,'apply') as apply,patch.object(runtime,'patch',return_value=[]),patch.object(runtime,'game_shift_supported',return_value=True),patch.object(runtime,'read',side_effect=['balanced','performance']),patch.object(runtime,'change_profile') as change:
        game=runtime.Game(path);game.begin(True)
        assert game.active and game.file.exists()
        game.end()
        assert [args.args[0] for args in change.call_args_list]==['performance','balanced']
        assert not game.active and not game.file.exists()
        apply.assert_called_with([],True)
    print('PASS gaming profile lifecycle')
    row='*:87:WPA2:12:34:56:78:90:AB:Test:Network'
    with patch.object(connections,'cli',side_effect=['enabled',row]):
        assert connections.wifi()==[('Test:Network','Đã kết nối','12:34:56:78:90:AB',True,'WPA2')]
    devices=connections.Devices()
    devices.rows=list(range(16));devices.move(3);assert devices.page==2
    devices.move(-1);assert devices.page==1
    print('PASS Wi-Fi parsing and pagination')
    canvas=cairo.ImageSurface(cairo.FORMAT_RGB24,1200,675)
    c=cairo.Context(canvas)
    for t in [0,1,2,3]:
        aurora.sky(c,675,t,7+t*4,(0,0),t==3)
    assert not hasattr(aurora,'Core')
    print('PASS animated sky without desktop emblem')
    class Workspace:
        def __init__(self,n):self.n=n
        def get_number(self):return self.n
    class Screen:
        def get_active_workspace(self):return Workspace(1)
        def get_windows_stacked(self):return []
    class Geometry:
        width,height=1920,1080
    screen=Screen()
    anim=effects.Motion(Geometry(),cairo.ImageSurface.create_from_png('city.png'),screen)
    names=[]
    def render(fn,duration):
        names.append(fn.__name__)
        for p in [0,.25,.5,.75,1]:fn(c,p)
    anim.animate=render
    anim.lock_changed(GLib.Variant('(b)',(True,)))
    anim.lock_changed(GLib.Variant('(b)',(False,)))
    anim.switch(screen,Workspace(0))
    anim.battery=True
    with patch.object(effects,'snapshot',side_effect=AssertionError('unexpected readback')):
        anim.switch(screen,Workspace(2))
    anim.gaming=True
    anim.switch(screen,Workspace(0))
    anim.gaming=False;anim.locked=True
    anim.switch(screen,Workspace(0))
    assert names==['portal','cube','cube']
    print('PASS unlock and workspace frames')

# The moving wheels, spray and road reflections must stay inside the car region.
def car_pixels(t,low=False):
    surface=cairo.ImageSurface(cairo.FORMAT_RGB24,1672,941)
    context=cairo.Context(surface)
    context.scale(1672/1200,1)
    aurora.drive(context,941,t,low)
    def sample(x,y):
        data=surface.get_data()
        return b''.join(bytes(data[(j*1672+x)*4:(j*1672+x+16)*4]) for j in range(y,y+20))
    assert not any(sample(500,500))
    return [sample(860,739),sample(1014,746),sample(1014,813)]
frames=[car_pixels(t) for t in (0,.04,.08)]
assert all(len(set(region))==3 for region in zip(*frames))
assert car_pixels(.4,True)[0]!=frames[0][0]
print('PASS animated wheels and reflected motion')

def skyline_frame(city,t):
    s=cairo.ImageSurface(cairo.FORMAT_RGB24,1672,941)
    c=cairo.Context(s);c.scale(1672/1200,1)
    city.paint(c,941,t)
    def region(x,y,w,h):
        return b''.join(bytes(s.get_data()[(row*1672+x)*4:(row*1672+x+w)*4]) for row in range(y,y+h))
    assert not any(region(980,696,100,68)), 'city overlaps car'
    towers=region(550,650,160,55)
    water=region(620,725,120,36)
    aurora.blossoms(c,941,t)
    return towers,water,region(30,250,295,400)
city=aurora.Waterfront()
assert all(a!=b for a,b in zip(skyline_frame(city,1),skyline_frame(city,1.5)))
print('PASS moving skyline, reflected lights, petals and vehicle mask')

def depth_frame(scene,t):
    s=cairo.ImageSurface(cairo.FORMAT_RGB24,1672,941)
    c=cairo.Context(s);c.scale(1672/1200,1)
    scene.distant(c,941,t)
    scene.road(c,941,t)
    data=s.get_data()
    def band(a,b):return bytes(data[a*6688:b*6688])
    assert not any(band(650,798))
    return band(260,490),band(840,939)
scene=aurora.Waterfront(cairo.ImageSurface.create_from_png('city.png'))
assert all(a!=b for a,b in zip(depth_frame(scene,0),depth_frame(scene,.4)))
print('PASS distant towers and wet road motion')

idle=runtime.IdleMemory()
assert not idle.due(True,0) and not idle.due(False,44)
assert not idle.due(True,50) and idle.due(True,95)
assert not idle.due(True,700) and not idle.due(False,701)
assert not idle.due(True,702) and idle.due(True,747)
assert not idle.due(False,748) and not idle.due(True,749) and not idle.due(True,810)
with patch.object(Path,'read_text',return_value='SwapFree: 0 kB'):
    assert not runtime.swap_available()
import hashlib
pixels=cairo.ImageSurface.create_from_png('city.png')
def digest():return hashlib.sha256(pixels.get_data()).digest()
before=digest()
if runtime.swap_available():
    advised=runtime.pageout_pixels(pixels)
    time.sleep(.25)
    print('Pageout accepted:',advised,next(x.strip() for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('VmSwap:')))
assert digest()==before
print('PASS idle delay, cooldown, swap fallback and lossless pixels')

def light_bands(t,low):
    s=cairo.ImageSurface(cairo.FORMAT_ARGB32,1200,675)
    aurora.atmosphere(cairo.Context(s),675,t,low)
    return [hashlib.sha256(s.get_data()[start*s.get_stride():end*s.get_stride()]).digest()
            for start,end in ((0,150),(160,320),(345,510),(532,675))]
for low in (False,True):
    assert all(a!=b for a,b in zip(light_bands(3,low),light_bands(3.6,low)))
print('PASS animated sky, moon, bridge and road in both power modes')

import landscapes
for name in landscapes.names:
    thumb=landscapes.thumbnail(name)
    assert thumb.get_width()==288 and thumb.get_height()==162
    if name=='city':continue
    assert GdkPixbuf.Pixbuf.get_file_info(str(landscapes.source(name)))[1:]==(3840,2160)
    for battery in (True,False):
        def landscape_frame(t):
            image=landscapes.base(name,320)
            context=cairo.Context(image)
            context.scale(320/1200,320/1200)
            landscapes.motion(context,675,name,t,battery)
            return hashlib.sha256(image.get_data()).digest()
        assert landscape_frame(1)!=landscape_frame(1.6)
print('PASS wallpaper thumbnails and live scenes on AC and battery')

from system_info import Battery
with tempfile.TemporaryDirectory() as folder:
    base=Path(folder)
    bat,ac,usb=[base/name for name in ('BAT0','AC','USB-C')]
    for device in (bat,ac,usb):device.mkdir()
    (bat/'type').write_text('Battery')
    (bat/'capacity').write_text('18')
    (bat/'voltage_now').write_text('12000000')
    (bat/'current_now').write_text('2500000')
    (usb/'online').write_text('0')
    reader=Battery(base)
    for online,status,expected in [
        ('1','Charging','charging'),('1','Not charging','paused'),('1','Full','full'),
        ('1','Discharging','draining'),('0','Discharging','battery'),('1','Unknown','unknown')]:
        (ac/'online').write_text(online)
        (bat/'status').write_text(status)
        assert reader.sample()==(expected,18,30 if expected=='charging' else None)
    (ac/'online').write_text('0')
    (usb/'online').write_text('1')
    (bat/'status').write_text('Charging')
    (bat/'power_now').write_text('21700000')
    assert reader.sample()==('charging',18,21.7)
    (bat/'power_now').unlink()
    (bat/'voltage_now').unlink()
    assert reader.sample()==('charging',18,None)
print('PASS AC, USB-C, battery states and power sensor fallback')

with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    cell=root/'BAT0'
    cell.mkdir()
    (cell/'type').write_text('Battery')
    reader=Battery(root)
    def simulate(**fields):
        (cell/'uevent').write_text('\n'.join('POWER_SUPPLY_'+k+'='+str(v) for k,v in fields.items()))
        reader.sample()
    levels=dict(CHARGE_FULL=3000000,CHARGE_FULL_DESIGN=5000000,CHARGE_NOW=1000000,CYCLE_COUNT=35)
    simulate(STATUS='Charging',CURRENT_NOW=2000000,**levels)
    assert reader.minutes==60 and reader.cycles==35 and reader.wear==40
    simulate(STATUS='Discharging',CURRENT_NOW=-500000,**levels)
    assert reader.minutes==120 and len(reader.rates)==1
    simulate(STATUS='Discharging',CURRENT_NOW=-1500000,**levels)
    assert reader.minutes==60
    simulate(STATUS='Full',**levels)
    assert reader.minutes is None
    simulate(STATUS='Charging',ENERGY_FULL=60000000,ENERGY_NOW=30000000,POWER_NOW=20000000)
    assert reader.minutes==90 and reader.wear is None and reader.unit=='Wh'
    simulate(STATUS='Discharging',TIME_TO_EMPTY_NOW=5400)
    assert reader.minutes==90
    simulate(STATUS='Discharging',CURRENT_NOW=0,**levels)
    assert reader.minutes is None
print('PASS charge/discharge estimates, smoothing, battery wear and missing data')
