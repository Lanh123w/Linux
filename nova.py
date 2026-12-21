import os,json
from inbox import Inbox
inbox=Inbox()
flight=None
from system_info import player,power,brightness,game_shift_supported,change_profile
has_gmax=game_shift_supported()
import gi, cairo, sys, math, time, datetime, subprocess, shutil, threading
from pathlib import Path
gi.require_version('Gtk','3.0')
gi.require_version('Wnck','3.0')
from gi.repository import Gtk,Gdk,GdkPixbuf,Gio,GLib,Wnck
from system_info import data as d,history,start
from math import pi,sin,cos
root=Path(__file__).resolve().parent
# Each output has its own widget state, but uses the same decoded pixels.
import landscapes
prefs=Path.home()/'.config/nova-os/settings.json'
try:config=json.loads(prefs.read_text())
except (OSError,ValueError):config={}
scene_key=config.get('wallpaper','city')
if not isinstance(scene_key,str) or scene_key not in landscapes.names:scene_key='city'
if 'background_surface' not in globals():
    background_surface=landscapes.base(scene_key)
ready_path=globals().get('ready_path',os.environ.get('NOVA_READY'))
cyan='48ddff'; violet='af53ff'; white='f4f6ff'; muted='b4bfe4'
icons={}; apps=[]; dock=[]; hits=[]
idx=0; offset=0; reveal=0; quick=False; light=False; query=''; hover=(-1,-1)
screen=Wnck.Screen.get_default()
screen.force_update()
import aurora,connections,effects,runtime,input_mode
from system_info import value,Battery
secondary=globals().get('secondary',False) or '--wallpaper' in sys.argv
devices=connections.Devices()
external_display=None if secondary else effects.Brightness()
waterfront=None
scene_cache=globals().get("scene_cache",{})
last_scene=0
popup_frost=None
frost=None if secondary else aurora.glass(background_surface)
gaming=on_battery=covered=False
trail=[];wheel_apps=[];grabbed=None
thumb=None;thumb_name=None;thumb_since=0
album=None;album_color='343979'

light=config.get('light',False)
def save():
    prefs.parent.mkdir(parents=True,exist_ok=True)
    config.pop("first_run",None)
    config.update(light=light,order=[a.get_id() for a in dock])
    tmp=prefs.with_suffix('.'+str(os.getpid()))
    tmp.write_text(json.dumps(config))
    tmp.replace(prefs)
    sync_theme()
    if not secondary and '--shell' in sys.argv:GLib.idle_add(update_targets)
palettes=[('Nebula','48ddff','af53ff'),('Aurora','46ffd5','4894ff'),('Sakura','ff93d4','eb58ff'),('Solar','ffcc60','ff693f')]
def sync_theme():
    global cyan,violet,light
    _,cyan,violet=palettes[config.get('palette',0)%len(palettes)]
    light=config.get('light',False)
    if gaming:cyan,violet,light='ff426a','d753ff',False
def preferences():
    global quick
    quick=False
    layers['quick'].hide()
    dialog=Gtk.Dialog(title='NOVA • Cá nhân hóa',transient_for=window,modal=True)
    dialog.add_buttons('Hủy',Gtk.ResponseType.CANCEL,'Lưu trên cả hai màn hình',Gtk.ResponseType.OK)
    content=dialog.get_content_area()
    content.set_spacing(14);content.set_border_width(22)
    output=Gtk.ComboBoxText()
    output.append('auto','Theo màn hình chính của Linux Mint')
    for i in range(display.get_n_monitors()):
        m=display.get_monitor(i)
        rect=m.get_geometry()
        name=m.get_model()
        if name:
            kind='Laptop' if name.startswith(('eDP','LVDS')) else 'Màn rời'
            output.append(name,f'{kind}  •  {name}  ({rect.width} × {rect.height})')
    previous=config.get('primary_output','auto')
    if not output.set_active_id(previous):
        output.append(previous,previous+'  •  chưa kết nối')
        output.set_active_id(previous)
    content.add(Gtk.Label(label='Màn hình chính NOVA'))
    content.add(output)
    choice=Gtk.ComboBoxText()
    for name,*_ in palettes:choice.append_text(name)
    choice.set_active(config.get('palette',0))
    speed=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,50,180,10)
    speed.set_value(config.get('speed',100))
    live=Gtk.CheckButton(label='Hình nền động và ánh sáng theo giờ')
    live.set_active(config.get('live',True))
    for item in [Gtk.Label(label='Màu neon'),choice,Gtk.Label(label='Tốc độ launcher (%)'),speed,live]:content.add(item)
    options={}
    for key,label,default in [('gaming','Tự nhận diện game và ẩn thông báo',True),
                              ('auto_gmax','Bật G MAX khi chơi game',False),
                              ('hud','Hiện FPS ước tính, CPU, GPU, nhiệt độ',False)]:
        opt=Gtk.CheckButton(label=label)
        opt.set_active(config.get(key,default))
        if key=='auto_gmax':opt.set_sensitive(has_gmax)
        content.add(opt);options[key]=opt
    extra=Gtk.Entry(placeholder_text='Tên tiến trình game khác, cách nhau bằng dấu phẩy')
    extra.set_text(', '.join(config.get('games',[])));content.add(extra)
    dialog.show_all()
    if dialog.run()==Gtk.ResponseType.OK:
        config.update({key:opt.get_active() for key,opt in options.items()})
        config['games']=[v.strip().casefold() for v in extra.get_text().split(',') if v.strip()]
        config['primary_output']=output.get_active_id()
        config.update(palette=choice.get_active(),speed=int(speed.get_value()),live=live.get_active())
        save()
        if previous!=config['primary_output'] and '--shell' in sys.argv:
            GLib.idle_add(reconfigure)
    dialog.destroy()
sync_theme()
def catalog(*a):
    global apps,dock,idx
    pool=sorted([a for a in Gio.AppInfo.get_all() if a.should_show()],key=lambda a:a.get_display_name().lower())
    dock=[]
    for group in ['gnome-terminal org.gnome.terminal.desktop xfce4-terminal xterm','nemo nautilus thunar','google-chrome chromium firefox','code.desktop codium','spotify rhythmbox','discord telegram','steam','pix xviewer eog','cinnamon-settings.desktop']:
        for key in group.split():
            app=next((a for a in pool if key in (a.get_id() or '').lower()),None)
            if app:
                dock.append(app);pool.remove(app);break
    order=config.get('order',[])
    if order:
        available=dock+pool
        fallback=dock.copy()
        dock=[app for app in available if app.get_id() in order][:11]
        if config.get("first_run"):dock.extend(a for a in fallback if a not in dock)
        dock=dock[:11]
        pool=[app for app in available if app not in dock]
    dock.sort(key=lambda a:order.index(a.get_id()) if a.get_id() in order else 999)
    apps=dock+pool
    idx=next((i for i,a in enumerate(dock) if 'code' in a.get_id().lower()),min(3,max(0,len(apps)-1)))
catalog()
watch=Gio.AppInfoMonitor.get()
watch.connect('changed',catalog)
groups=[('Tất cả',''),('Mạng','Network'),('Code','Development'),('Nhạc','AudioVideo'),('Đồ họa','Graphics'),('Công cụ','Utility'),('Hệ thống','System')]
group=0
def next_group():
    global group,idx,query
    query='';idx=0
    group=(group+1)%len(groups)
def filtered():
    keyword=query.casefold()
    for prefix in ('mở ','chạy ','tìm '):
        if keyword.startswith(prefix):keyword=keyword[len(prefix):]
    return [a for a in apps if keyword in a.get_display_name().casefold() and (not group or groups[group][1] in (getattr(a,'get_categories',lambda:'')() or '').split(';'))]
def pin(app):
    if app in dock:
        if len(dock)>1:dock.remove(app)
    elif len(dock)<11:dock.append(app)
    else:message('Dock tối đa 11 ứng dụng');return
    save()
def dnd():
    opts=Gio.Settings.new('org.cinnamon.desktop.notifications')
    opts.set_boolean('display-notifications',not opts.get_boolean('display-notifications'))
def external(*args):
    try:subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    except OSError:message('Không tìm thấy '+args[0])
def networks(kind):
    global quick
    quick=True;inbox.visible=False
    devices.show(kind)
    layers['quick'].show()
def wifi_networks():networks('Wi-Fi')
def bluetooth_devices():networks('Bluetooth')
def draw_devices():
    y=max(37,min(108,H-570))
    box(920,y,270,514,17,alpha=.99)
    txt(938,y+32,devices.kind,17,white,True)
    txt(1123,y+30,'Quay lại',11,cyan)
    hit(1105,y,84,44,devices.close)
    txt(938,y+57,devices.note,10,muted)
    if not devices.busy:
        txt(1125,y+57,'Quét lại',10,cyan)
        hit(1105,y+43,84,28,lambda:devices.show(devices.kind))
    for i,row in enumerate(devices.rows[7*devices.page:7*devices.page+7]):
        top=y+72+i*51
        box(932,top,246,46,10,'182348',.92,cyan if row[3] else '414e82')
        txt(944,top+19,row[0],11,white,True,False,198)
        info=row[1]+(' • Bấm để ngắt' if row[3] and devices.kind=='Bluetooth' else '')
        txt(944,top+35,info,9,cyan if row[3] else muted,False,False,202)
        txt(1155,top+28,'✓' if row[3] else '›',16,cyan)
        hit(932,top,246,46,lambda row=row:devices.choose(row,layers['quick']))
    txt(946,y+457,'‹',20,cyan);txt(989,y+455,f'{devices.page+1} / {max(1,(len(devices.rows)+6)//7)}',11)
    txt(1050,y+457,'›',20,cyan)
    hit(930,y+430,48,38,lambda:devices.move(-1));hit(1030,y+430,48,38,lambda:devices.move(1))
    txt(1055,y+493,'Cài đặt nâng cao ↗',11,cyan,True,True)
    def advanced():
        global quick
        quick=False
        if devices.kind=='Wi-Fi':external('cinnamon-settings','network')
        else:external('blueman-manager')
        devices.close()
    hit(932,y+468,244,40,advanced)
def assistant():
    global quick
    quick=False;layers['quick'].hide()
    dialog=Gtk.Dialog(title='NOVA • Tìm nhanh',transient_for=window,modal=True)
    dialog.set_default_size(530,340)
    area=dialog.get_content_area();area.set_border_width(20);area.set_spacing(10)
    entry=Gtk.SearchEntry();entry.set_placeholder_text('Mở Chrome, tìm tệp, xem RAM, GPU, quạt…')
    area.add(entry)
    results=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4);area.add(results)
    actions=[]
    def choose(fn):
        dialog.response(Gtk.ResponseType.OK);fn()
    def update(*args):
        for row in results.get_children():row.destroy()
        actions.clear()
        q=entry.get_text().strip().casefold()
        for prefix in ('mở ','tìm ','xem ','chạy '):
            if q.startswith(prefix):q=q[len(prefix):]
        def add(label,fn):
            if len(actions)>=6:return
            actions.append(fn)
            button=Gtk.Button(label=label);button.set_halign(Gtk.Align.FILL)
            button.connect('clicked',lambda *_:choose(fn));results.add(button)
        if not q or any(k in q for k in ['quạt','ram','gpu','nhiệt','cpu','máy','hiệu năng','swap']):
            mem=Path('/proc/meminfo').read_text().splitlines()
            swap=next(int(x.split()[1]) for x in mem if x.startswith('SwapTotal:'))
            numbers=d.get('nums',[None]*3)
            gpu=str(numbers[1])+'%' if numbers[1]!=None else 'chưa có dữ liệu'
            results.add(Gtk.Label(label=f"CPU {numbers[0]}%    •    RAM {numbers[2]}%    •    Swap {swap/1048576:.0f} GiB"))
            results.add(Gtk.Label(label='RTX 3050  '+gpu+'    •    Quạt  '+' / '.join(d.get('fans',[]))+' rpm'))
        if not q or q.startswith(('tệp','file','thư mục')):
            add('Tìm tệp trong thư mục cá nhân',lambda:external(sys.executable,'-B',str(root/'explorer.py'),q.partition(' ')[2]))
        for label,fn in [('Cá nhân hóa',preferences),('Thông báo',notifications),('Lịch',lambda:external('gnome-calendar')),('Cài đặt hệ thống',lambda:external('cinnamon-settings'))]:
            if q in label.casefold():add(label,fn)
        for app in apps:
            if q in app.get_display_name().casefold():add(app.get_display_name(),lambda a=app:launch(a))
        if not results.get_children():results.add(Gtk.Label(label='Không có kết quả. Thử tên ứng dụng hoặc “tệp”.'))
        results.show_all()
    entry.connect('changed',update)
    entry.connect('activate',lambda *_:choose(actions[0]) if actions else None)
    update();dialog.show_all();dialog.run();dialog.destroy()
from functools import lru_cache

@lru_cache(maxsize=96)
def rgb(hex):
    return tuple(int(hex[i:i+2],16)/255 for i in (0,2,4))

def color(hex,alpha=1):
    c.set_source_rgba(*rgb(hex),alpha)
def line(points,col=cyan,w=1,alpha=1):
    c.new_path()
    for x,y in points:c.line_to(x,y)
    color(col,alpha);c.set_line_width(w);c.stroke()
def box(x,y,w,h,r=12,col=None,alpha=.86,edge='5664a1'):
    c.new_path()
    for i,(a,b) in enumerate([(x+w-r,y+r),(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r)]):
        c.arc(a,b,r,(i-1)*pi/2,i*pi/2)
    if light:
        col={None:'f3f7ff','030720':'eef3ff','101639':'e8efff','1b2447':'dbe6fa','251d50':'d8d4ff','20274c':'dce5fa','182348':'dce5fa','242b50':'cdd9ef','111535':'e3ebff','631ab3':'afadff','145cff':'9bcaff','2539a7':'c8dfff','5213bd':'b9acff'}.get(col,col)
        edge='7889b2' if edge=='5664a1' else edge
        alpha=max(.92,alpha) if alpha>.6 else alpha
    c.close_path();color(col or '090f2c',alpha);c.fill_preserve()
    color(edge,.55);c.set_line_width(.85);c.stroke()
@lru_cache(maxsize=128)
def short_label(s,size,bold,limit,factor):
    # The caller has selected the same font and scale on the current context.
    if c.text_extents(s).width<=limit:return s
    lo,hi=0,len(s)
    while lo+1<hi:
        mid=(lo+hi)//2
        if c.text_extents(s[:mid]+'…').width<=limit:lo=mid
        else:hi=mid
    return s[:lo]+'…'

def txt(x,y,s,size=12,col=white,bold=False,center=False,limit=999):
    c.select_font_face('DejaVu Sans',0,int(bold));c.set_font_size(size)
    s=str(s)
    if limit<999 or len(s)>48:s=short_label(s[:512],size,bold,limit,scale)
    if light:
        col={white:'101d3b',muted:'455879',cyan:'005693',violet:'6227ac','78deff':'04589b','c5a6ff':'58239a','ff899f':'ab143a','ffc34d':'ad5600'}.get(col,col)
    color(col);c.move_to(x-c.text_extents(s).x_advance/2 if center else x,y);c.show_text(s)
def arc(x,y,r,start,end,col,w=2,alpha=1):
    c.new_path();c.arc(x,y,r,start,end);color(col,alpha);c.set_line_width(w);c.stroke()
def icon(app,x,y,size):
    key=(str(app) if isinstance(app,str) else app.get_id(),size)
    if key not in icons:
        if len(icons)>=48:icons.pop(next(iter(icons)))
        theme=Gtk.IconTheme.get_default()
        try:
            info=theme.lookup_icon(app,size,Gtk.IconLookupFlags.FORCE_SIZE) if isinstance(app,str) else theme.lookup_by_gicon(app.get_icon(),size,Gtk.IconLookupFlags.FORCE_SIZE)
            icons[key]=info.load_icon()
        except Exception: icons[key]=theme.load_icon('application-x-executable',size,Gtk.IconLookupFlags.FORCE_SIZE)
    p=icons[key];c.save();c.translate(x-size/2,y-size/2);c.scale(size/p.get_width(),size/p.get_height());Gdk.cairo_set_source_pixbuf(c,p,0,0);c.paint();c.restore()
def hit(x,y,w,h,fn): hits.append((x,y,w,h,fn))
def message(s):
    subprocess.Popen(['notify-send','-t','2500','NOVA',s])
    return False
def run(*args):
    def worker():
        try: subprocess.run(args,check=True,timeout=8,stderr=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
        except Exception: GLib.idle_add(message,'Không thực hiện được '+args[0])
    threading.Thread(target=worker,daemon=True).start()
def launch(a):
    close_menu()
    try:a.launch([],None)
    except GLib.Error:message('Không mở được '+a.get_display_name())
def workspace(n):
    if screen.get_workspace(n):screen.get_workspace(n).activate(Gtk.get_current_event_time())
def overview():
    global switcher
    switcher=Gtk.Menu()
    for win in reversed(screen.get_windows_stacked()):
        if win.is_skip_tasklist():continue
        ws=win.get_workspace()
        label=(str(ws.get_number()+1) if ws else '•')+'    '+(win.get_name() or '')[:58]
        item=Gtk.MenuItem(label=label)
        def focus(item,win=win,ws=ws):
            if ws:ws.activate(Gtk.get_current_event_time())
            win.activate(Gtk.get_current_event_time())
        item.connect('activate',focus)
        switcher.append(item)
    if not switcher.get_children():switcher.append(Gtk.MenuItem(label='Chưa có cửa sổ'))
    switcher.show_all()
    switcher.popup_at_pointer(Gtk.get_current_event())
def settings():
    global quick
    devices.close()
    inbox.visible=False
    quick=not quick
    global popup_frost
    popup_frost=None
    if quick:
        close_menu()
        if not gaming and covered:
            popup_frost=effects.blur_region(geo,scale,max(37,min(108,H-570)))
def mode():
    global light
    light=not light;save();refresh()
battery_reader=Battery()
charge=battery_reader.sample() if not secondary else ('ac',None,None)
charge_since=time.monotonic()
charge_styles={
    'charging':('Đang sạc','43f5bb','075c51'),
    'full':('Pin đã đầy','5af2d7','08554d'),
    'paused':('Cắm điện · Không sạc','ffbf63','84410a'),
    'draining':('Cắm điện · Pin giảm','ff9571','9b3925'),
    'battery':('Đang dùng pin','9dcaff','284b92'),
    'unknown':('Chưa rõ trạng thái','ffca83','7a4918'),
    'ac':('Nguồn AC','9dcaff','284b92')}

battery_dialog=None
def duration(minutes):
    if minutes is None:return 'Đang ước tính'
    hours,mins=divmod(minutes,60)
    return f'{hours} giờ {mins:02d} phút' if hours else f'{mins} phút'

def battery_details():
    reader=battery_reader
    state,pct,_=charge
    def capacity(v):
        if v is None:return '—'
        return f'{v:g} {reader.unit}'
    estimate='—'
    if state in ('charging','draining','battery'):
        estimate=duration(reader.minutes)
    elif state=='full':estimate='Đã đầy'
    return [
        ('Trạng thái',charge_styles[state][0]+(f'  ·  {pct}%' if pct is not None else '')),
        ('Dự kiến sạc đầy' if state=='charging' else 'Thời gian còn lại',estimate),
        ('Công suất tại pin',f'{reader.watts:g} W' if reader.watts is not None else '—'),
        ('Sức khỏe pin',f'{100-reader.wear:.1f}%' if reader.wear is not None else '—'),
        ('Độ chai pin',f'{reader.wear:.1f}%' if reader.wear is not None else '—'),
        ('Dung lượng sạc đầy',capacity(reader.full)),
        ('Dung lượng thiết kế',capacity(reader.design)),
        ('Chu kỳ sạc',str(reader.cycles) if reader.cycles is not None else '—')]

def show_battery():
    global battery_dialog,quick
    if battery_dialog:
        battery_dialog.present()
        return
    quick=False
    layers['quick'].hide()
    dialog=battery_dialog=Gtk.Dialog(title='NOVA • Pin và nguồn',transient_for=window,modal=True)
    dialog.add_button('Đóng',Gtk.ResponseType.CLOSE)
    dialog.set_name('novaBattery')
    style=Gtk.CssProvider()
    style.load_from_data(b'''
    #novaBattery {background:linear-gradient(125deg,#091128,#20183f);color:#eef4ff;}
    #novaBattery label {color:#e4efff;}
    #novaBattery button {background:#283563;border:1px solid #736ad2;border-radius:10px;padding:7px 18px;}
    #novaBattery button:hover {background:#4c4a9f;}
    ''')
    Gtk.StyleContext.add_provider_for_screen(dialog.get_screen(),style,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    dialog.set_resizable(False)
    dialog.set_position(Gtk.WindowPosition.CENTER_ON_PARENT)
    grid=Gtk.Grid(row_spacing=14,column_spacing=38,margin=24)
    dialog.get_content_area().add(grid)
    title=Gtk.Label(xalign=0)
    title.set_markup('<span size="large" weight="bold" foreground="#799aff">PIN VÀ NGUỒN</span>')
    grid.attach(title,0,0,2,1)
    cells=[]
    for i in range(8):
        left,right=Gtk.Label(xalign=0),Gtk.Label(xalign=1)
        cells.append((left,right))
        grid.attach(left,0,i+1,1,1);grid.attach(right,1,i+1,1,1)
    hint=Gtk.Label(label='Thời gian ước tính thay đổi theo tốc độ sạc và mức sử dụng.',xalign=0)
    hint.get_style_context().add_class('dim-label')
    grid.attach(hint,0,9,2,1)
    def update():
        for i,((left,right),(name,val)) in enumerate(zip(cells,battery_details())):
            left.set_text(name)
            if i in (1,3,4):
                ink='#ff906b' if i==4 else '#54e4c1'
                right.set_markup(f'<span weight="bold" foreground="{ink}">{val}</span>')
            else:right.set_text(val)
    dialog.update_battery=update
    update()
    dialog.show_all()
    try:dialog.run()
    finally:
        battery_dialog=None
        dialog.update_battery=None
        Gtk.StyleContext.remove_provider_for_screen(dialog.get_screen(),style)
        dialog.destroy()

def charge_badge():
    state,pct,watts=charge
    if state=='ac' or gaming:return
    label,bright,dark=charge_styles[state]
    ink=dark if light else bright
    if state=='charging' and watts is not None:label+=f'  ·  {watts:g} W'
    if state=='battery' and pct is not None and pct<=20:
        ink='992035' if light else 'ff8c99'
        label='Pin yếu  ·  '+str(pct)+'%'
    mins=battery_reader.minutes
    if mins is not None:
        eta=f'{mins//60}h{mins%60:02d}' if mins>=60 else f'{mins} phút'
        if state=='charging':label=f'Đầy sau ~{eta}'+(f' · {watts:.0f}W' if watts else '')
        elif state=='battery':label=('Pin yếu · ' if pct is not None and pct<=20 else '')+f'Còn ~{eta}'
        elif state=='draining':label=f'Pin giảm · ~{eta}'
    age=time.monotonic()-charge_since
    x,y=531,5
    box(x,y,155,25,12,'101639',.97,ink)
    if age<3 or state=='charging':
        # Fast confirmation on plug/unplug, then a slower flowing charge light.
        phase=(age/1.5 if age<3 else (age-3)/3)%1
        cx=x+11+133*phase
        aurora.glow(c,cx,y+23,9,ink,.72*sin(pi*phase))
        line([(cx-7,y+24),(cx+7,y+24)],ink,1.5,sin(pi*phase))
    if state=='charging':
        color(ink);c.move_to(550,9)
        for px,py in [(542,18),(547,18),(545,26),(554,15),(549,15)]:c.line_to(px,py)
        c.close_path();c.fill()
    else:
        txt(548,22,'✓' if state=='full' else '●' if state=='battery' else '!',12,ink,True,True)
    txt(618,21,label,9 if len(label)>19 else 10,ink,True,True,127)

def charge_icon():
    state,pct,_=charge
    _,bright,dark=charge_styles[state]
    ink=dark if light else bright
    if state=='battery' and pct is not None and pct<=20:ink='b82942' if light else 'ff8190'
    txt(973,22,'AC' if state=='ac' else '—' if pct is None else f'{pct}%',11,ink,True,True)
    if state=='ac':return
    box(992,11,21,13,3,'101639',.94,ink)
    line([(1015,15),(1015,20)],ink,2)
    if pct:
        color(ink,.74)
        c.rectangle(994,13,17*min(100,max(0,pct))/100,9);c.fill()
    if state=='charging':
        c.move_to(1005,9);c.line_to(998,18);c.line_to(1002,18)
        c.line_to(1000,26);c.line_to(1008,16);c.line_to(1004,16);c.close_path()
        color('09283b');c.set_line_width(2);c.stroke_preserve()
        color('aaffdb');c.fill()

def panel_brand(ctx):
    aurora.panel_logo(ctx,0 if gaming else time.monotonic(),light,
                      0<=hover[0]<125 and 0<=hover[1]<35,violet)

def crystal(x,y,w,h,r=15,opacity=.91):
    # A single vector fill and rim, no additional blur surfaces.
    c.new_path()
    for i,(a,b) in enumerate(((x+w-r,y+r),(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r))):
        c.arc(a,b,r,(i-1)*pi/2,i*pi/2)
    c.close_path()
    fill=cairo.LinearGradient(x,y,x+w*.36,y+h)
    shades=('ffffff','edf4ff','dcdfff') if light else ('233055','0c1534','171234')
    for stop,tint in zip((0,.53,1),shades):
        fill.add_color_stop_rgba(stop,*rgb(tint),max(.94,opacity) if light else opacity)
    c.set_source(fill);c.fill_preserve()
    rim=cairo.LinearGradient(x,y,x+w,y+h)
    for stop,tint,a in ((0,cyan,.78),(.42,'8a9bcf',.26),(1,violet,.74)):
        rim.add_color_stop_rgba(stop,*rgb(tint),a)
    c.set_source(rim);c.set_line_width(.9);c.stroke()

def draw(widget,ctx):
    global c,W,H
    global hits
    c=ctx;hits=regions.setdefault(widget,[]);regions_initialized=bool(hits)
    W=1200;H=height*1200/width
    c.scale(width/W,width/W)
    x1,y1,x2,y2=c.clip_extents()
    if widget in layers.values():
        c.set_operator(cairo.OPERATOR_CLEAR);c.paint();c.set_operator(cairo.OPERATOR_OVER)
    else:
        c.save();c.scale(W/background_surface.get_width(),H/background_surface.get_height())
        c.set_source_surface(background_surface)
        c.get_source().set_extend(cairo.EXTEND_PAD)
        c.paint();c.restore()
    if widget is not None and widget is layers.get('top') and x2<=689 and regions_initialized and (x2<=131 or x1>=529):
        box(0,0,W,35,0,'030720',.96)
        if x2<=131:panel_brand(c)
        else:charge_badge()
        return
    # A waveform update only needs the frosted music card and its timeline.
    panel_y=max(37,min(108,H-570))
    if (not secondary and regions_initialized and x1>=934 and x2<=1176
            and y1>=panel_y+325 and y2<=panel_y+362 and thumb is None
            and (widget is globals().get('window') or
                 (widget is layers.get('quick') and not inbox.visible and not devices.kind))):
        panel(timeline_only=True)
        return
    # Wheel-only repaints must preserve the desktop hit map.
    scene_only=(not secondary and regions_initialized and widget is globals().get('window')
                and x1>=0 and x2<920 and y1>160 and y2<H-70 and thumb is None)
    car_only=(not secondary and regions_initialized and widget is globals().get('window')
              and x1>535 and x2<920 and y1>H*.68 and y2<H-70)
    # Small media repaints must not rebuild every dock icon or replace hit targets.
    media_only=(not secondary and regions_initialized and widget is globals().get('window')
                and x1>=930 and y1>max(37,min(108,H-570))+260
                and y2<max(37,min(108,H-570))+365 and thumb is None)
    if not (car_only or scene_only or media_only):hits.clear()
    if secondary and widget in layers.values():
        if widget is layers.get('wheel') and reveal:wheel()
        return
    now=datetime.datetime.now()
    if widget not in layers.values():
        live=config.get('live',True) and not gaming
        t=time.monotonic() if live else 0
        mouse=(max(-1,min(1,hover[0]/600-1)),max(-1,min(1,hover[1]/H*2-1))) if live else (0,0)
        if live and scene_key!='city':
            landscapes.motion(c,H,scene_key,last_scene or t,on_battery)
        elif live:
            global waterfront
            if waterfront is None:
                if not scene_cache:scene_cache['city']=aurora.Waterfront(background_surface)
                waterfront=scene_cache['city']
            # Keep partial wheel and audio repaints aligned with the last city frame.
            scene_time=last_scene or t
            if y2>H*.233 and y1<H*.67 and x2>363:
                waterfront.distant(c,H,scene_time)
            if y2>H*.847:
                waterfront.road(c,H,last_road or scene_time)
            if y2>H*.43 and y1<H*.824 and x2>240:
                waterfront.paint(c,H,scene_time,on_battery)
            aurora.sky(c,H,scene_time,now.hour+now.minute/60,mouse,on_battery)
            if not car_only:
                aurora.atmosphere(c,H,scene_time,on_battery)
            if x1<560 and y2>H*.25:aurora.blossoms(c,H,scene_time,on_battery)
            if x2>545 and x1<938 and y2>H*.69 and y1<H*.90:
                aurora.drive(c,H,t,on_battery)
        if secondary:return
        if media_only:
            hits=[]
            panel()
            return
        if car_only:return
    if scene_only:return
    active=screen.get_active_workspace()
    n=active.get_number() if active else 0
    box(0,0,W,35,0,'030720',.96)
    if y1<35 and x1<130:
        panel_brand(c)
    line([(135,9),(135,27)],violet,2);txt(155,22,'Workspace  '+str(n+1)+'   ⌄',11)
    txt(303,22,'▤   Cửa sổ',11,muted)
    hit(286,0,115,35,overview)
    hit(133,0,150,35,lambda:workspace((n+1)%max(1,screen.get_workspace_count())))
    for i,name in enumerate(['network-wireless' if d.get('wifi') else 'network-offline','bluetooth' if d.get('bt') else 'bluetooth-disabled','preferences-system-notifications','audio-volume-high']):
        icon(name,850+30*i,17,17)
    charge_icon()
    charge_badge()
    txt(1022,22,now.strftime('%d/%m/%Y   %H:%M:%S'),11)
    txt(1168,23,'⌄',18);hit(1155,0,45,35,settings);hit(810,0,345,35,settings)
    hit(898,0,25,35,notifications)
    hit(1012,0,140,35,lambda:external('gnome-calendar'))
    hit(953,0,66,35,show_battery)
    if not gaming and charge[0]!='ac':hit(531,0,155,35,show_battery)
    txt(401,22,'Tệp',11,muted)
    box(438,6,75,23,11,'182348',.8,cyan)
    txt(475,21,'Tìm nhanh',10,cyan,True,True)
    if gaming:txt(550,22,'⚡ GAMING',11,cyan,True)
    hit(440,0,68,35,assistant)
    if (Path(GLib.get_user_runtime_dir())/'nova-recording').exists():
        txt(697,22,'● REC',10,'ff528a',True)
    current_input=value(str(Path(GLib.get_user_runtime_dir())/'nova-input'))
    txt(786,22,'VI' if current_input=='Unikey' else 'EN' if current_input else '··',11,cyan,True)
    hit(781,0,29,35,input_mode.toggle)
    txt(737,22,'Khóa',11,muted)
    hit(721,0,60,35,lambda:external('cinnamon-screensaver-command','--lock'))
    hit(395,0,50,35,lambda:external(sys.executable,'-B',str(root/'explorer.py')))
    hit(0,0,125,35,preferences)
    if inbox.unread:box(913,6,7,7,3,violet,1)
    if widget is not None and widget is layers.get('top'):return
    if widget is not None and widget is layers.get('quick'):
        hits.clear()
        if devices.kind:draw_devices()
        elif inbox.visible:draw_inbox()
        else:panel()
        return
    if widget is not None and widget is layers.get('wheel'):
        if reveal:wheel()
        return
    if y1<167 and y2>43 and x1<917:
        c.save();c.translate(-67,0)
        for w in [14,8,4]:arc(132,105,58,pi/2,3*pi/2,cyan,w,.08)
        crystal(74,47,116,116,58)
        for j in range(12):
            angle=j*pi/6
            line([(132+r*cos(angle),105+r*sin(angle)) for r in (49,53)],muted,1,.65)
        end=-pi/2+now.minute*pi/30
        arc(132,105,58,-pi/2,end,cyan,2.5)
        arc(132+58*cos(end),105+58*sin(end),2.2,0,2*pi,cyan,2)
        txt(132,106,now.strftime('%H:%M'),27,white,False,True)
        txt(132,125,['Thứ Hai','Thứ Ba','Thứ Tư','Thứ Năm','Thứ Sáu','Thứ Bảy','Chủ Nhật'][now.weekday()],11,white,False,True)
        txt(132,140,now.strftime('%d/%m/%Y'),10,muted,False,True)
        for x,w in [(209,140),(360,344),(714,139),(865,116)]:crystal(x,51,w,106)
        arc(239,88,16,0,2*pi,'ffbb65',6,.18)
        arc(239,88,7,0,2*pi,'ffca7a',14)
        txt(225,110,'☁',48)
        line([(224,120),(333,120)],muted,.8,.3)
        txt(283,100,d.get('weather','— °C'),19);txt(225,141,'TP. Hồ Chí Minh',11,muted,True)
        for i,(name,col) in enumerate(zip(['CPU',d.get('gpu_label','GPU'),'RAM'],[cyan,violet,"36d8ac"])):
            x=398+i*103;v=d.get('nums',[None]*3)[i]
            arc(x,90,18,0,2*pi,'354069',6);arc(x,90,18,-pi/2,-pi/2+(v or 0)*pi/50,col,6)
            txt(x+27,79,name,10);txt(x+27,104,str(v)+'%' if v!=None else ('Ngủ' if i==1 and 'ngủ' in d.get('discrete','') else '—'),15)
            if i:line([(x-26,69),(x-26,142)],muted,.65,.26)
            points=[(x+68-j*2,144-k*.3) for j,k in enumerate(reversed(tuple(history[i])))]
            if points:
                c.new_path();c.move_to(points[0][0],147)
                for point in points:c.line_to(*point)
                c.line_to(points[-1][0],147);c.close_path()
                color(col,.14);c.fill();line(points,col,1.3)
                arc(*points[0],1.2,0,2*pi,col,1.5)
        for i in range(2):
            y=75+i*45
            if not i:disk=shutil.disk_usage("/")
            used,total=(disk.used/2**30,disk.total/2**30) if i==0 else d.get('swap',(0,0))
            icon('drive-harddisk' if not i else 'media-flash',739,y,23)
            txt(756,y-2,['SSD • Mint','Swap'][i],10);txt(756,y+11,f'{used:.1f} / {total:.0f} GiB',10)
            line([(728,y+22),(839,y+22)],'303958',4);line([(728,y+22),(728+111*used/max(1,total),y+22)],violet if not i else cyan,4)
        txt(877,71,'CPU  '+str(d.get('temp','—'))+'°C',12)
        txt(877,92,'GPU  '+str(d.get('gpu_temp','—'))+'°C',12)
        txt(877,117,' / '.join(d.get('fans',[])) or '—',10,cyan)
        txt(954,117,'rpm',8,muted)
        txt(877,141,d.get('discrete','GPU'),10,violet,False,False,98)
        c.restore()
    items=dock+minimized_windows()
    spacing=dock_spacing(len(items))
    y=H-36;length=(len(items)+2)*spacing+25;left=(1200-length)/2
    crystal(left,y-32,length,60,22)
    line([(left+20,y+28),(left+82,y+28)],cyan,2);line([(left+length-82,y+28),(left+length-20,y+28)],violet,2)
    for i,a in enumerate([None]+items+['user-trash']):
        x=600+(i-(len(items)+1)/2)*spacing
        big=abs(hover[0]-x)<spacing/2 and abs(hover[1]-y)<32
        if big:box(x-spacing*.46,y-31,spacing*.92,54,min(14,spacing*.4),'2539a7',.52,cyan)
        if i in (0,len(items)+1):
            sep=x+spacing*(.5 if i==0 else -.5)
            line([(sep,y-15),(sep,y+13)],muted,.8,.34)
        if a is None:
            for u in [-1,0,1]:
                for v in [-1,0,1]:box(x+u*8-2,y+v*8-2,4,4,1,muted)
            fn=open_menu
        elif isinstance(a,str):icon(a,x,y,min(34,int(spacing*.85)));fn=lambda:run('gio','open','trash:///')
        else:
            temporary=isinstance(a,Wnck.Window)
            win=a if temporary else matching(a)
            size=max(5,min(48 if big else 34,int(spacing*.88)))
            if temporary:
                pix=a.get_icon()
                if pix:
                    c.save();c.translate(x-size/2,y-size/2-(8 if big else 0))
                    c.scale(size/pix.get_width(),size/pix.get_height())
                    Gdk.cairo_set_source_pixbuf(c,pix,0,0);c.paint();c.restore()
                else:icon('application-x-executable',x,y,size)
            else:icon(a,x,y-8 if big else y,size)
            if big:
                label=(a.get_name() or 'Cửa sổ') if temporary else a.get_display_name()
                box(x-85,y-74,170,27,8);txt(x,y-56,label,11,white,False,True,155)
            if win:
                if win.is_minimized():line([(x-6,y+22),(x+6,y+22)],cyan,2.5)
                else:arc(x,y+22,2,0,2*pi,cyan,2)
            fn=(lambda a=a:restore_window(a)) if temporary else (lambda a=a:activate(a))
        hit(x-spacing/2,y-32,spacing,62,fn)
    for j in range(min(screen.get_workspace_count(),5)):
        x=1148-j*36;box(x,H-46,31,30,7,'631ab3' if j==n else '111535');txt(x+15,H-26,j+1,12,white,False,True);hit(x,H-46,31,30,lambda j=j:workspace(j))
    if thumb is not None and widget in (globals().get('window'),layers.get('dock')) and not gaming:
        px,py=hover
        tw=thumb.get_width()/scale;th=thumb.get_height()/scale
        lx=max(195,min(1005-tw,px-tw/2))
        box(lx-4,H-119-th,tw+8,th+8,8,edge=cyan)
        c.save();c.translate(lx,H-115-th);c.scale(1/scale,1/scale)
        Gdk.cairo_set_source_pixbuf(c,thumb,0,0);c.paint();c.restore()
    if widget is not None and widget is globals().get('window'):
        panel()
    if quick and widget is None:
        if devices.kind:draw_devices()
        elif inbox.visible:draw_inbox()
        else:panel()
    if reveal and (widget is None or widget is layers.get("wheel")):wheel()
    else:line([(2,H/2-34),(2,H/2+34)],cyan,3)
def notifications():
    global quick
    devices.close()
    close_menu()
    quick=True
    inbox.visible=True
    inbox.unread=inbox.page=0
def draw_inbox():
    y=max(37,min(108,H-570))
    box(920,y,270,514,17,alpha=.99)
    txt(936,y+30,'Thông báo',16,white,True)
    txt(1140,y+30,'Quay lại',11,cyan,False,True)
    hit(1090,y,97,45,lambda:setattr(inbox,'visible',False))
    if not inbox.items:
        txt(1055,y+172,'Chưa có thông báo' if inbox.online else 'Không kết nối được D-Bus',13,muted,False,True)
    for j,(clock,app,title,body) in enumerate(list(inbox.items)[inbox.page*4:inbox.page*4+4]):
        b=y+45+68*j
        box(932,b,246,62,9,'182348')
        txt(942,b+16,app,10,cyan,False,False,151)
        txt(1110,b+16,clock,10,muted)
        txt(942,b+34,title,12,white,True,False,218)
        txt(942,b+50,body,10,muted,False,False,218)
        txt(1158,b+19,'×',16)
        hit(1148,b,30,31,lambda j=j:dismiss(j))
    txt(939,y+346,'‹',20);txt(966,y+345,f'{inbox.page+1} / {max(1,(len(inbox.items)+3)//4)}')
    txt(1020,y+346,'›',20);txt(1091,y+345,'Xóa tất cả',12,violet,True)
    hit(930,y+318,35,48,lambda:inbox.move(-1))
    hit(1006,y+318,42,48,lambda:inbox.move(1))
    hit(1080,y+318,106,48,inbox.clear)
def dismiss(j):
    pos=inbox.page*4+j
    if pos<len(inbox.items):del inbox.items[pos]
    inbox.move(0)
def airplane():
    global flight
    if flight is None:
        dlg=Gtk.MessageDialog(transient_for=layers['quick'],modal=True,message_type=Gtk.MessageType.QUESTION,buttons=Gtk.ButtonsType.OK_CANCEL,text='Tắt Wi-Fi và Bluetooth?')
        dlg.format_secondary_text('Các kết nối không dây này sẽ bị ngắt.')
        ok=dlg.run()==Gtk.ResponseType.OK
        dlg.destroy()
        if not ok:return
        flight=(d.get('wifi'),d.get('bt'))
        run('nmcli','radio','wifi','off');run('bluetoothctl','power','off')
    else:
        if flight[0]:run('nmcli','radio','wifi','on')
        if flight[1]:run('bluetoothctl','power','on')
        flight=None
power_items=[('Suspend','Ngủ','78deff'),('Reboot','Khởi động lại','c5a6ff'),('PowerOff','Tắt máy','ff899f')]
def send_power(action):
    if action not in {item[0] for item in power_items}:return
    def worker():
        try:
            if action in ('PowerOff','Reboot'):
                sounds=Gio.Settings.new('org.cinnamon.sounds')
                if sounds.get_boolean('logout-enabled'):
                    try:subprocess.run(['paplay',sounds.get_string('logout-file')],timeout=1.4,stderr=subprocess.DEVNULL)
                    except (OSError,subprocess.SubprocessError):pass
            bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
            bus.call_sync('org.freedesktop.login1','/org/freedesktop/login1',
                'org.freedesktop.login1.Manager',action,GLib.Variant('(b)',(True,)),None,
                Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION,60000,None)
        except GLib.Error as err:
            external('notify-send','NOVA • Không thực hiện được',err.message)
    threading.Thread(target=worker,daemon=True).start()

def confirm_power(action):
    global quick
    label=next(name for code,name,_ in power_items if code==action)
    quick=False;layers['quick'].hide()
    dialog=Gtk.Dialog(title='NOVA OS',transient_for=window,modal=True)
    dialog.set_keep_above(True);dialog.set_position(Gtk.WindowPosition.CENTER_ON_PARENT)
    dialog.set_name('novaPower')
    style=Gtk.CssProvider()
    style.load_from_data(b'''
    #novaPower, #novaPower box {background:#0e1535;color:#f2f5ff;}
    #novaPower label {color:#e9edff;}
    #novaPower button {background:#293458;border:1px solid #586590;border-radius:10px;padding:8px 18px;}
    #novaPower button:hover {background:#404d7a;}
    #novaPower button#go {background:#5930a5;}
    #novaPower button#go:hover {background:#7744d1;}
    ''')
    screen=dialog.get_screen()
    Gtk.StyleContext.add_provider_for_screen(screen,style,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    dialog.add_button('Hủy',Gtk.ResponseType.CANCEL)
    dialog.add_button(label,Gtk.ResponseType.OK).set_name('go')
    dialog.set_default_response(Gtk.ResponseType.CANCEL)
    area=dialog.get_content_area();area.set_border_width(24);area.set_spacing(14)
    title=Gtk.Label();title.set_markup('<span size="large" weight="bold">'+label+'?</span>')
    area.add(title)
    area.add(Gtk.Label(label='Máy sẽ chuyển sang chế độ ngủ.' if action=='Suspend' else 'Hãy lưu công việc trước khi tiếp tục.'))
    dialog.show_all()
    result=dialog.run()
    dialog.destroy()
    Gtk.StyleContext.remove_provider_for_screen(screen,style)
    if result==Gtk.ResponseType.OK:send_power(action)

def fan_control(request):
    def worker():
        try:change_profile(request)
        except (RuntimeError,subprocess.SubprocessError,OSError):
            GLib.idle_add(message,'Không đổi được chế độ quạt')
        GLib.idle_add(refresh_once)
    threading.Thread(target=worker,daemon=True).start()

def panel(timeline_only=False):
    global album,album_color
    c.save();y=max(37,min(108,H-570));c.translate(920,y)
    c.save()
    for i,(px,py) in enumerate([(253,17),(253,497),(17,497),(17,17)]):c.arc(px,py,17,(i-1)*pi/2,i*pi/2)
    c.close_path();c.clip()
    if quick and popup_frost and not gaming:
        c.scale(270/popup_frost.get_width(),514/popup_frost.get_height());c.set_source_surface(popup_frost)
    else:
        c.translate(-920,-y);c.scale(3,H/225);c.set_source_surface(frost)
    c.paint();c.restore()
    crystal(0,0,270,514,17,.81)
    if timeline_only:
        box(14,265,242,97,col=(album_color if album and not light else None),alpha=.89)
        draw_timeline()
        c.restore()
        return
    shine=135+106*sin(time.monotonic()*.8) if not gaming else 135
    line([(shine-12,1),(shine+12,1)],cyan,1.6,.94)
    line([(258-shine,513),(282-shine,513)],violet,1.6,.88)
    txt(17,31,'✦',20,violet);txt(42,29,'Quick Settings',13,white,True);txt(237,30,'⚙',20)
    hit(1145,y,65,46,preferences)
    txt(179,30,'DND' if not Gio.Settings.new('org.cinnamon.desktop.notifications').get_boolean('display-notifications') else 'Im lặng',10,cyan)
    hit(1090,y,55,42,dnd)
    for i,(name,on,mark,fn) in enumerate([
        ('Wi-Fi',d.get('wifi'),'◉',wifi_networks),
        ('Bluetooth',d.get('bt'),'B',bluetooth_devices),
        ('Kính tối' if light else 'Kính sáng',light,'☾' if light else '☀',mode),
        ('Máy bay',flight is not None,'✈',airplane)]):
        x=40+63*i;box(x-19,51,38,38,19,'145cff' if on else '242b50')
        if on:arc(x,70,21,-pi*.88,-pi*.12,cyan,1.6)
        txt(x,77,mark,21,white,False,True);txt(x,108,name,10,white,False,True)
        if i<2:txt(x,123,'Thiết bị ›' if i==1 else 'Chọn mạng ›',9,muted,False,True)
        hit(920+x-30,y+44,60,76,fn)
    for i,key in enumerate(['bright','volume']):
        v=slider_level(key,d.get(key));b=154+i*37
        if key=='bright' and external_display.name:
            for j,(label,current,name) in enumerate([('Laptop',v,'bright'),(external_display.name+('' if external_display.bus else ' • mềm'),slider_level('external',external_display.level),'external')]):
                xx=15+j*124
                txt(xx,b-5,label,9,muted,False,False,80)
                txt(xx+85,b-5,str(current)+'%' if current!=None else '—',9)
                line([(xx,b+6),(xx+111,b+6)],'454b70',4)
                end=xx+1.11*(current or 0)
                line([(xx,b+6),(end,b+6)],cyan if not j else violet,4)
                box(end-4,b+2,8,8,4,white,1,violet)
                hit(920+xx,y+b-17,111,36,name)
            continue
        txt(17,b+6,['☀','♫'][i],20,white if i else 'ffc34d')
        line([(48,b),(220,b)],'333957',5)
        if v!=None:
            x=48+min(v,100)*1.72;line([(48,b),(x,b)],'425eff',5);box(x-6,b-6,12,12,6,white,1,violet)
        txt(228,b+4,str(v)+'%' if v!=None else '—',11)
        hit(968,y+b-15,172,30,key)
    for i,(name,fn) in enumerate([('Thông báo'+(' · '+str(inbox.unread) if inbox.unread else ''),notifications),('Pin tiết kiệm' if not d.get('save') else '✓ Tiết kiệm',lambda:fan_control('balanced' if d.get('save') else 'power-saver'))]):
        box(14+124*i,216,117,39,10,'20274c');txt(72+124*i,240,name,12,white,False,True);hit(934+124*i,y+216,117,39,fn)
    if d.get('cover') is not album:
        album=d.get('cover');album_color=aurora.tint(album)
    box(14,265,242,97,col=(album_color if album and not light else None),alpha=.89)
    c.save();c.translate(0,-3)
    cover=d.get('cover')
    if cover is None:
        icon('audio-x-generic',49,300,44)
    else:
        c.save()
        c.new_path()
        for i,(x,b) in enumerate([(68,281),(68,319),(30,319),(30,281)]):
            c.arc(x,b,7,(i-1)*pi/2,i*pi/2)
        c.close_path();c.clip()
        w,h=cover.get_width(),cover.get_height()
        zoom=52/min(w,h)
        c.translate(49-w*zoom/2,300-h*zoom/2)
        c.scale(zoom,zoom)
        Gdk.cairo_set_source_pixbuf(c,cover,0,0);c.paint();c.restore()
    c.restore()
    track=(d.get('music') or 'Chưa phát nhạc').split('|')
    txt(83,283,track[0],12,white,True,False,162);txt(83,298,(track+[''])[1],10,muted,False,False,162)
    for i,cmd in enumerate(['previous','play-pause','next']):
        txt(94+52*i,320,['◀◀','Ⅱ' if d.get('playing') else '▶','▶▶'][i],13)
        hit(1000+52*i,y+302,46,25,lambda cmd=cmd:media(cmd))
    hit(941,y+269,56,56,show_media)
    draw_timeline()
    txt(15,379,'Quạt' if has_gmax else 'Quạt tản nhiệt',10,muted,True)
    if has_gmax:
        active=d.get('profile')=='performance'
        box(51,365,83,18,8,'b02d50' if active else '251d50',1,'ff7496' if active else violet)
        txt(92,378,'● G MAX' if active else 'G MAX',10,'ffffff' if active else white,True,True)
        hit(971,y+364,83,21,lambda:fan_control('g-max'))
    for i,rpm in enumerate(d.get('fans',[])[:2]):
        xx=147+i*58
        aurora.turbine(c,xx,375,int(rpm),cyan if i==0 else violet,0 if gaming else time.monotonic())
        txt(xx+10,373,['CPU','GPU'][i],7,muted,True)
        txt(xx+10,382,rpm,9,white,True)
    for i,(key,label) in enumerate([('power-saver','Êm'),('balanced','Cân bằng'),('performance','Hiệu năng')]):
        x=14+i*82
        selected=d.get('profile')==key
        box(x,386,78,28,9,'145cff' if selected else '1b2447',.97,cyan if selected else '474f80')
        txt(x+39,404,label,11,white,selected,True)
        hit(920+x,y+386,78,28,lambda k=key:fan_control(k))
    c.save();c.translate(0,52)
    for i,(action,label,tint) in enumerate(power_items):
        x=14+i*82
        box(x,370,78,44,10,'1b2447',.95,'474f80')
        cx=x+39
        if i==0:
            arc(cx,384,6,.2,4.55,tint,1.7)
            arc(cx+4,381,6,1.99,3.91,tint,1.7)
        elif i==1:
            arc(cx,384,6,-2.45,2.55,tint,1.7)
            line([(cx-5,376),(cx-5,381),(cx,381)],tint,1.7)
        else:
            arc(cx,384,6,-.93,4.07,tint,1.7)
            line([(cx,376),(cx,383)],tint,1.8)
        txt(cx,407,label,10,tint,True,True)
        hit(920+x,y+422,78,44,lambda a=action:confirm_power(a))
    box(14,422,242,30,10,'251d50',.92,violet)
    txt(135,442,'⇄   Về Cinnamon',12,white,True,True)
    hit(934,y+474,242,30,Gtk.main_quit)
    c.restore();c.restore()

def show_media():
    global quick
    quick=False
    t=d.get('timeline')
    if not t:return
    def worker():
        try:
            import dbus
            bus=dbus.SessionBus(private=True)
            if any(tag in t[0][0].lower() for tag in ('chrom','coccoc')):
                from chrome_host import focus
                try:
                    proxy=bus.get_object('org.freedesktop.DBus','/org/freedesktop/DBus')
                    pid=dbus.Interface(proxy,'org.freedesktop.DBus').GetConnectionUnixProcessID(t[0][0])
                finally:bus.close()
                if focus(t[0][2],t[4]>0,pid):return
                external('notify-send','NOVA','Không xác định được tab. Kiểm tra tiện ích NOVA trong trình duyệt đang phát.')
            else:
                try:dbus.Interface(bus.get_object(t[0][0],'/org/mpris/MediaPlayer2'),'org.mpris.MediaPlayer2').Raise(timeout=1)
                finally:bus.close()
        except Exception:GLib.idle_add(message,'Không mở được trình phát')
    threading.Thread(target=worker,daemon=True).start()
scrub=None
def stamp(us):
    secs=max(0,int(us//1000000))
    hours,rem=divmod(secs,3600)
    minutes,secs=divmod(rem,60)
    return (f'{hours}:' if hours else '')+f'{minutes:02d}:{secs:02d}'
def draw_timeline():
    track,pos,total,since,rate,can=d.get('timeline',(None,0,0,0,0,False))
    pos=max(0,pos+(time.monotonic()-since)*rate*1000000)
    part=min(1,pos/total) if total>0 else 0
    if scrub and track==scrub[0]:part=scrub[1]
    x=26+218*part
    line([(26,335),(244,335)],'3b4267',3)
    if part>0:
        grad=cairo.LinearGradient(26,0,x,0)
        grad.add_color_stop_rgb(0,.59,.17,1);grad.add_color_stop_rgb(1,.16,.81,1)
        c.set_source(grad);c.move_to(26,335);c.line_to(x,335);c.set_line_width(3);c.stroke()
    if total>0 and can:
        box(x-6,329,12,12,6,cyan,.24,cyan)
        box(x-3.5,331.5,7,7,3.5,white,1,cyan)
    txt(25,354,stamp(part*total if total>0 else pos),10,cyan if scrub else muted)
    end=stamp(total) if total>0 else '--:--'
    txt(245-len(end)*6,354,end,10,muted)
    for i,val in enumerate(d.get('wave',(0,)*32)):
        x=81+i*3.45
        h=.55+6.8*val if d.get('playing') else .55
        c.new_path();c.move_to(x,350-h);c.line_to(x,350+h)
        c.set_source_rgba(.67-.45*i/31,.32+.55*i/31,1,.94 if h>1 else .5)
        c.set_line_width(2.15);c.set_line_cap(cairo.LINE_CAP_ROUND);c.stroke()
def fraction(e):
    return max(0,min(1,((e.x_root-geo.x)/scale-946)/218))
# Only the GTK thread owns the target and in-flight state. Each device has
# one outstanding command and at most one newer target, even on slow DDC buses.
sliding=None
targets={}
busy_levels=set()
confirmed={}

def slider_level(key,actual):
    if key in confirmed and (not sliding or sliding[0]!=key) and d.get('level_sample',0)>=confirmed[key]:
        confirmed.pop(key)
        targets.pop(key,None)
    return targets.get(key,actual)

def redraw_levels():
    y=max(37,min(108,H-570))
    if not quick:
        window.queue_draw_area(int(926*scale),int((y+128)*scale+geo.y-window.get_position()[1]),
                           math.ceil(260*scale),math.ceil(84*scale))
    if quick:layers['quick'].queue_draw_area(0,int(128*scale),math.ceil(272*scale),math.ceil(85*scale))

def write_level(key,v):
    if key=='external':
        external_display.change(v)
        return
    cmd=[*power,brightness+'SetPercentage',str(v)] if key=='bright' else [
        'pactl','set-sink-volume','@DEFAULT_SINK@',str(v)+'%']
    subprocess.run(cmd,timeout=4,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def send_level(key):
    v=targets[key]
    def worker():
        ok=True
        try:write_level(key,v)
        except (OSError,subprocess.SubprocessError):ok=False
        GLib.idle_add(level_done,key,v,ok)
    threading.Thread(target=worker,daemon=True).start()
    return False

def level_done(key,v,ok):
    if targets[key]!=v:
        GLib.timeout_add(16,send_level,key)
        return False
    busy_levels.discard(key)
    if not ok or key=='external':
        targets.pop(key)
        if not ok:message('Không thể chỉnh '+('âm lượng' if key=='volume' else 'độ sáng'))
    else:
        # Ignore samples collected before this command completed.
        confirmed[key]=time.monotonic()
    redraw_levels()
    return False

def slide(e):
    key,left,length=sliding
    minimum=0 if key=='volume' else (5 if external_display.bus else 25) if key=='external' else 1
    x=(e.x_root-geo.x)/scale
    v=max(minimum,min(100,round((x-left)*100/length)))
    if targets.get(key)==v:return
    confirmed.pop(key,None)
    targets[key]=v
    redraw_levels()
    if key not in busy_levels:
        busy_levels.add(key)
        send_level(key)

def motion(w,e):
    global scrub
    if sliding:
        slide(e)
        return True
    if scrub:
        scrub=(scrub[0],fraction(e))
        repaint_bar()
def repaint_bar():
    if gaming or animation.locked or (covered and not quick):return True
    if scrub or d.get('timeline',('',0,0,0,0))[4]:
        if not quick:
            window.queue_draw_area(round(936*scale),round((max(37,min(108,H-570))+326)*scale+geo.y-window.get_position()[1]),round(238*scale),round(35*scale))
        if quick:layers['quick'].queue_draw_area(int(18*scale),int(327*scale),int(238*scale),int(35*scale))
    return True
def commit_seek(target):
    try:player(seek=target)
    except Exception:GLib.idle_add(message,'Trình phát không cho tua')
    GLib.idle_add(refresh_once)
def refresh_once():
    refresh()
    return False
def choose_group(number):
    global group,idx,query
    group=number;idx=0;query=''
def wheel():
    c.save();cy=H*.514;c.translate((reveal-1)*290,cy)
    r=min(211,H*.31)
    c.new_path();c.arc(-43,0,r,-pi/2,pi/2);color('eaf0ff' if light else '080c29',.94);c.fill()
    for radius in [r,r-77]:
        for w,alpha in [(18,.07),(9,.17),(2,1)]:
            arc(-43,0,radius,-pi/2,0,violet,w,alpha);arc(-43,0,radius,0,pi/2,cyan,w,alpha)
    pool=filtered()
    wheel_apps.clear()
    for i in range(1,len(trail)):
        line([(px,py-cy) for px,py,_ in trail[i-1:i+1]],cyan,1+i*.27,.055*i)
    arc(-43,0,r-116,-1.19,1.19,violet,1,.7)
    for k,(label,_) in enumerate(groups):
        a=(k-3)*.33;gx=-34+(r-113)*cos(a);gy=(r-113)*sin(a)
        box(gx-12,gy-11,24,22,10,'5213bd' if k==group else '182348',.96,cyan if k==group else '495593')
        txt(gx,gy+4,['✦','◎','<>','♫','◈','⚙','▤'][k],10,white,True,True)
        hit(gx-12,cy+gy-11,24,22,lambda k=k:choose_group(k))
    txt(10,121,query or groups[group][0],10,cyan,True,False,66)
    txt(9,7,'‹',24);txt(5,28,f'{idx+1 if pool else 0}/{len(pool)}',8)
    hit(0,cy-24,32,48,close_menu)
    if not pool:
        box(82,-23,176,46);txt(96,4,'Không tìm thấy ứng dụng',11)
    for j in range(-min(4,len(pool)//2),min(5,(len(pool)+1)//2)):
        a=pool[(idx+j)%len(pool)];angle=(j+offset)*.314
        x=-10+(r-72)*cos(angle);y=(r-31)*sin(angle)
        if not j:
            for pad in (10,6,3):
                box(x-40-pad,y-29-pad,80+2*pad,58+2*pad,14,'414df9',.14,'3138ad')
            box(x-40,y-29,80,58,12,'2539a7',.85,cyan)
            box(x+41,y-23,155,46,10)
            txt(x+51,y-3,a.get_display_name(),11,white,True,False,136);txt(x+51,y+13,'Mở ứng dụng    ↵',10,muted)
        size=44 if not j else 33-abs(j)*2
        aurora.glow(c,x,y+3,size*.9,cyan if not j else '343889',.55)
        c.save();c.translate(x,y);c.scale(1,.98-.17*abs(sin(angle)))
        c.rotate(angle*.13);icon(a,0,0,size);c.restore()
        wheel_apps.append((x,cy+y,a))
        hit(x-21,cy+y-21,212 if not j else 42,42,lambda a=a:launch(a))
    c.restore()
opened=False
def open_menu():
    global opened,quick
    opened=True;quick=False;inbox.visible=False
    if layers:
        layers['wheel'].show()
        layers['wheel'].present()
def close_menu():
    global opened,query,idx,group
    group=0;opened=False;query='';idx=min(idx,max(0,len(apps)-1))
def advance(step):
    global idx,offset
    idx=(idx+step)%max(1,len(filtered()));offset=max(-2,min(2,offset+step))
scroll_total=scroll_time=0
scroll_target=None
def scroll(w,e):
    global scroll_total,scroll_time,scroll_target
    direction=e.direction
    if direction==Gdk.ScrollDirection.SMOOTH:
        _,dx,dy=e.get_scroll_deltas()
        if not dy:return True
        now=time.monotonic()
        if scroll_target is not w or now-scroll_time>.3 or dy*scroll_total<0:
            scroll_total=0
        scroll_target,scroll_time=w,now
        scroll_total+=dy
        if abs(scroll_total)<.6:return True
        step=1 if scroll_total>0 else -1
    elif direction in (Gdk.ScrollDirection.UP,Gdk.ScrollDirection.DOWN):
        step=1 if direction==Gdk.ScrollDirection.DOWN else -1
    else:return False
    scroll_total=0
    if w is layers.get('quick') and devices.kind:
        devices.move(step);w.queue_draw()
    elif w is layers.get('quick') and inbox.visible:
        inbox.move(step);w.queue_draw()
    elif opened:advance(step)
    elif w is layers.get('top'):
        active=screen.get_active_workspace()
        if active:workspace((active.get_number()+step)%screen.get_workspace_count())
    return True
drag=None;press_point=None
def dock_index(e):
    x,y=(e.x_root-geo.x)*1200/width,(e.y_root-geo.y)*1200/width
    count=len(dock)+len(minimized_windows())
    k=round((x-600)/dock_spacing(count)+(count-1)/2)
    return k if H-68<y<H and 0<=k<len(dock) else None
pressed_button=None
def press(w,e):
    global pressed_button
    pressed_button=(w,getattr(e,'button',1))
    begin_press(w,e)
    return True

def begin_press(w,e):
    global drag
    global press_point,scrub,sliding
    sliding=None
    scrub=None
    if not secondary and w in (window,layers['quick']) and not inbox.visible and not devices.kind and getattr(e,'button',1)==1:
        x=(e.x_root-geo.x)/scale
        y=(e.y_root-geo.y)/scale-max(37,min(108,H-570))
        yy=(e.y_root-geo.y)/scale
        for a,b,l,h,fn in reversed(regions.get(w,[])):
            if fn in ('bright','external','volume') and a-4<=x<=a+l+4 and b<=yy<b+h:
                sliding=(fn,a,l)
                slide(e)
                return
        if 940<=x<=1170 and 327<=y<=359:
            timeline=d.get('timeline')
            if timeline and timeline[2]>0 and timeline[5]:
                scrub=(timeline[0],fraction(e))
                repaint_bar()
            return
    global grabbed
    grabbed=None
    if w is layers.get('wheel'):
        xx,yy=(e.x_root-geo.x)/scale,(e.y_root-geo.y)/scale
        grabbed=next((a for ax,ay,a in wheel_apps if abs(ax-xx)<23 and abs(ay-yy)<23),None)
    press_point=(e.x_root,e.y_root)
    drag=None if secondary else dock_index(e)
def click(w,e):
    global pressed_button
    # Consume the press before a modal dialog starts a nested GTK event loop.
    if pressed_button!=(w,getattr(e,'button',1)):
        return True
    pressed_button=None
    dispatch_click(w,e)
    return True

def set_scene(key):
    global scene_key,background_surface,waterfront,frost,last_scene,last_road
    if not isinstance(key,str) or key not in landscapes.names or key==scene_key:return
    surface=landscapes.base(key)
    glass=aurora.glass(surface)
    scene_cache.clear()
    scene_key=key
    waterfront=None
    last_scene=last_road=0
    background_surface=animation.bg=surface
    frost=glass
    for view in globals().get('other_outputs',[]):
        view.scene_key=key
        view.background_surface=view.animation.bg=surface
        view.waterfront=None
        view.last_scene=view.last_road=0
        view.window.queue_draw()
    refresh()
    GLib.idle_add(runtime.trim_unused)

def pick_scene(owner):
    chosen=landscapes.choose(owner,scene_key)
    if chosen:
        set_scene(chosen)
        config.update(wallpaper=chosen,live=True)
        save()
        refresh()

def desktop_menu(e):
    from explorer import glass_menu
    glass_menu(window,e,[
        ('Tệp NOVA',lambda:external(sys.executable,'-B',str(root/'explorer.py'))),
        ('Đổi hình nền động…',lambda:globals().get('main_picker',pick_scene)(window)),
        ('Cá nhân hóa',preferences),
        ('Màn hình',lambda:external('cinnamon-settings','display')),
        ('Cài đặt hệ thống',lambda:external('cinnamon-settings')),
        ('Làm mới',refresh)])

def dispatch_click(w,e):
    global drag,scrub,sliding
    if sliding:
        slide(e)
        sliding=None
        return
    if scrub:
        target=(scrub[0],fraction(e))
        scrub=None
        threading.Thread(target=commit_seek,args=(target,),daemon=True).start()
        return
    if secondary and w is window:
        if getattr(e,'button',1)==3:desktop_menu(e)
        else:close_menu()
        return
    if w is window and getattr(e,'button',1)==3 and press_point and not (
            930<=(e.x_root-geo.x)/scale<=1053 and
            44<=(e.y_root-geo.y)/scale-max(37,min(108,H-570))<=120):
        dx=e.x_root-press_point[0]
        if abs(dx)>100*scale:
            ws=screen.get_active_workspace()
            if ws:workspace((ws.get_number()+(1 if dx<0 else -1))%screen.get_workspace_count())
        else:desktop_menu(e)
        return
    if w is layers.get('wheel') and press_point and e.y_root>geo.y+height-75*scale:
        slot=dock_index(e)
        if slot is None and abs((e.x_root-geo.x)/scale-600)<(len(dock)+2)*27.5:
            slot=len(dock) if e.x_root>geo.x+width/2 else 0
        if grabbed and slot is not None:
            if grabbed in dock:dock.remove(grabbed)
            if len(dock)<11:dock.insert(slot,grabbed);save()
            else:message('Dock tối đa 11 ứng dụng')
        close_menu();refresh();return
    if getattr(e,'button',1)==3 and w is layers.get('wheel'):
        pool=filtered()
        if grabbed:pin(grabbed)
        elif pool:pin(pool[idx%len(pool)])
        refresh();return
    end=dock_index(e)
    if drag is not None and end is not None and end!=drag:
        dock.insert(end,dock.pop(drag));drag=None;save();refresh();return
    global quick
    x,y=(e.x_root-geo.x)*1200/width,(e.y_root-geo.y)*1200/width
    for a,b,l,h,fn in reversed(regions.get(w,[])):
        if a<=x<a+l and b<=y<b+h:
            if fn is wifi_networks and getattr(e,'button',1)==3:
                run('nmcli','radio','wifi','off' if d.get('wifi') else 'on')
            elif fn is bluetooth_devices and getattr(e,'button',1)==3:
                run('gdbus','call','--session','--dest','org.blueman.Applet',
                    '--object-path','/org/blueman/Applet','--method',
                    'org.blueman.Applet.SetBluetoothStatus','false' if d.get('bt') else 'true')
            elif callable(fn):fn()
            break
    else:quick=False;close_menu()
    refresh()
def key(w,e):
    global query,idx,quick
    k=Gdk.keyval_name(e.keyval)
    if k=='Tab' and opened:next_group()
    elif k=='Escape':
        if opened:close_menu()
        elif quick:quick=False
        else:return
    elif opened and k in ('Up','Down'):advance(1 if k=='Down' else -1)
    elif opened and k=='Return' and filtered():launch(filtered()[idx])
    elif k=='BackSpace' or chr(Gdk.keyval_to_unicode(e.keyval)).isprintable():
        if not opened:open_menu()
        query=query[:-1] if k=='BackSpace' else query+chr(Gdk.keyval_to_unicode(e.keyval));idx=0
    refresh()
def tick():
    global hover,reveal,offset,quick
    if animation.locked:return True
    _,px,py=pointer.get_position()
    x,y=(px-geo.x)*1200/width,(py-geo.y)*1200/width
    old=hover;hover=(x,y)
    if 0<=x<9 and 0<=y<H and not opened and (old[0]>=9 or old[0]<0):open_menu()
    if opened and old!=hover and (x>344 or x<0) and 0<=old[0]<=344:
        if not layers['wheel'].get_window() or not (layers['wheel'].get_window().get_device_position(pointer)[3] & Gdk.ModifierType.BUTTON1_MASK):close_menu()
    if not secondary and 1185<x<1200 and 0<=y<8 and not quick and old[1]>=8:settings()
    if quick and not sliding and not scrub and old!=hover and (x<0 or x>1200 or y<0 or y>H):quick=False
    global popup_frost
    if not quick:
        if layers['quick'].get_visible():window.queue_draw()
        popup_frost=None
        inbox.visible=False
        if devices.kind:devices.close()
    if layers:
        layers['quick'].set_visible(quick)
        layers['wheel'].set_visible(opened or reveal>0)
        if not secondary and 0<x<1200 and (H-6<y<H or (pressed_button and grabbed and y>H-100)):layers['dock'].show()
        elif y<H-118 or x<0 or x>1200:layers['dock'].hide()
    anim=reveal!=int(opened) or offset!=0
    reveal=max(0,min(1,reveal+(.115 if opened else -.115)*config.get('speed',100)/100))
    offset=offset*.81 if abs(offset)>.02 else 0
    if opened:
        now=time.monotonic()
        if old!=hover:trail.append((x,y,now))
        if trail:
            trail[:]=[pt for pt in trail[-12:] if now-pt[2]<.27]
            anim=True
    else:trail.clear()
    if anim:layers['wheel'].queue_draw()
    if secondary:return True
    global thumb,thumb_name,thumb_since
    if not (H-90<y<H or H-90<old[1]<H or thumb_name):return True
    count=len(dock)+len(minimized_windows())
    k=round((x-600)/dock_spacing(count)+(count-1)/2)
    candidate=dock[k] if not gaming and H-68<y<H and 0<=k<len(dock) else None
    if candidate!=thumb_name:
        thumb_name=candidate;thumb_since=time.monotonic()
        if thumb is not None:
            thumb=None;window.queue_draw();layers['dock'].queue_draw()
    elif candidate and thumb is None and time.monotonic()-thumb_since>.42:
        thumb_since=time.monotonic()+1.1
        win=matching(candidate)
        if win:
            thumb=effects.snapshot(win,(int(192*scale),int(116*scale))) or win.get_icon()
            if thumb:layers['dock'].show();layers['dock'].queue_draw()
    if old!=hover and (0<x<1200 or 0<old[0]<1200) and (y>H-90 or old[1]>H-90):
        window.queue_draw_area(0,int(height-width*.17),width,int(width*.18))
        layers['dock'].queue_draw()
    return True
display=Gdk.Display.get_default()
output_index=globals().get('output_index',os.environ.get('NOVA_MONITOR'))
monitor=display.get_monitor(int(output_index)) if output_index is not None else display.get_primary_monitor()
geo=monitor.get_geometry()
pointer=display.get_default_seat().get_pointer()
width,height=geo.width,geo.height
regions={};layers={}
def media(cmd):
    def worker():
        try:player({'play-pause':'PlayPause','previous':'Previous','next':'Next'}[cmd])
        except Exception:GLib.idle_add(message,'Không có trình phát tương thích')
    threading.Thread(target=worker,daemon=True).start()
def matches(app,win):
    if win.is_skip_tasklist():return False
    def norm(s):return (s or '').lower().replace('-','').split(' (')[0]
    key=norm(app.get_id()).removesuffix('.desktop')
    names={norm(win.get_class_group_name()),norm(win.get_class_instance_name())}-{''}
    explicit=norm(getattr(app,'get_startup_wm_class',lambda:None)())
    if explicit and explicit in names:return True
    return bool(names & {key,key.split('.')[-1],norm(os.path.basename(app.get_executable() or ''))})

def minimized_windows():
    windows=[win for win in screen.get_windows() if win.is_minimized() and not win.is_skip_tasklist()
             and not any(matches(app,win) for app in dock)]
    return sorted(windows,key=lambda w:w.get_xid())

def dock_spacing(count):return min(55,780/(count+2))

minimized_at={}
def matching(app):
    wins=[w for w in reversed(screen.get_windows_stacked()) if matches(app,w)]
    return max(wins,key=lambda w:(w.is_minimized(),minimized_at.get(w.get_xid(),0)),default=None)

def restore_window(win):
    stamp=Gtk.get_current_event_time() or GdkX11.x11_get_server_time(window.get_window())
    ws=win.get_workspace()
    if ws and ws!=screen.get_active_workspace():ws.activate(stamp)
    if win.is_minimized():win.unminimize(stamp)
    win.activate(stamp)

def activate(app):
    win=matching(app)
    if win:restore_window(win)
    else:launch(app)

def update_targets(*args):
    extra=minimized_windows()
    for win in screen.get_windows():
        if win.is_skip_tasklist():continue
        count=len(dock)+len(extra)
        slot=next((i for i,app in enumerate(dock) if matches(app,win)),None)
        if slot is None:
            if win in extra:slot=len(dock)+extra.index(win)
            else:
                slot=len(dock)+sum(w.get_xid()<win.get_xid() for w in extra)
                count+=1
        x=600+(slot-(count-1)/2)*dock_spacing(count)
        win.set_icon_geometry(geo.x+round((x-17)*scale),geo.y+height-round(53*scale),round(34*scale),round(34*scale))
    window.queue_draw();layers['dock'].queue_draw()
    return False

def watch_window(screen,win):
    def changed(w,mask,state):
        if mask & Wnck.WindowState.MINIMIZED:
            if w.is_minimized():minimized_at[w.get_xid()]=time.monotonic()
            else:minimized_at.pop(w.get_xid(),None)
            GLib.idle_add(update_targets)
    win.connect('state-changed',changed)
    win.connect('class-changed',lambda *_:GLib.idle_add(update_targets))
    if screen is not None:GLib.idle_add(update_targets)

def forget_window(screen,win):
    minimized_at.pop(win.get_xid(),None)
    GLib.idle_add(update_targets)

if '--preview' in sys.argv:width,height=1600,900
scale=width/1200
if '--preview' in sys.argv:
    quick=True;reveal=1
    start();time.sleep(4)
    d.update(music='',playing=False,cover=None)
    d.pop('timeline',None)
    d['wave']=[0]*32
    surf=cairo.ImageSurface(cairo.FORMAT_RGB24,width,height)
    draw(None,cairo.Context(surf));surf.write_to_png(str(root/'preview.png'));sys.exit()
from Xlib import display as xd,Xatom
from gi.repository import GdkX11
scale=width/1200
H=height/scale
def refresh():
    window.queue_draw()
    for layer in layers.values():
        if layer.get_visible():layer.queue_draw()
    return True
def pane(name,x,y,w,h):
    win=Gtk.Window()
    win.set_title('NOVA '+name+' · '+str(monitor.get_model()))
    win.set_decorated(False)
    win.set_skip_taskbar_hint(True);win.set_skip_pager_hint(True)
    win.set_type_hint(Gdk.WindowTypeHint.NORMAL if name=='Desktop' else Gdk.WindowTypeHint.DOCK)
    if name=='Desktop':win.set_focus_on_map(False)
    win.set_keep_below(name=='Desktop')
    win.set_keep_above(name!='Desktop')
    win.stick()
    win.set_app_paintable(True)
    visual=win.get_screen().get_rgba_visual()
    if visual:win.set_visual(visual)
    left,top=round(x*scale),round(y*scale)
    win.move(geo.x+left,geo.y+top)
    win.set_default_size(round(w*scale),round(h*scale))
    win.add_events(Gdk.EventMask.BUTTON1_MOTION_MASK|Gdk.EventMask.SMOOTH_SCROLL_MASK|Gdk.EventMask.SCROLL_MASK|Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK)
    def paint(widget,ctx):
        ctx.translate(-left,geo.y-widget.get_position()[1] if name=='Desktop' else -top)
        draw(widget,ctx)
    for event,fn in [('draw',paint),('motion-notify-event',motion),('scroll-event',scroll),('button-press-event',press),('button-release-event',click),('key-press-event',key),('destroy',Gtk.main_quit)]:win.connect(event,fn)
    return win
top_height=0 if secondary else 35
window=pane('Desktop',0,top_height,1200,H-top_height)
layers['top']=pane('top',0,0,1200,35)
layers['wheel']=pane('wheel',0,H*.514-222,340,444)
layers['quick']=pane('quick',919,max(37,min(108,H-570))-1,272,516)
layers['dock']=pane('dock',190,H-245,820,245)
layers['dock'].realize()
layers['dock'].input_shape_combine_region(cairo.Region(cairo.RectangleInt(0,round(175*scale),round(820*scale),round(70*scale))))
window.show()
if not secondary:
    inbox.start()
    layers['top'].show()
def reserve():
    if secondary:
        if window.get_mapped() and ready_path:
            Path(ready_path).touch()
        return False
    conn=xd.Display()
    top=conn.create_resource_object('window',layers['top'].get_window().get_xid())
    if geo.y==0:
        top.change_property(conn.intern_atom('_NET_WM_STRUT_PARTIAL'),Xatom.CARDINAL,32,[0,0,round(35*scale),0,0,0,0,0,geo.x,geo.x+width-1,0,0])
    conn.sync();conn.close()
    if regions.get(window) and regions.get(layers['top']) and ready_path:
        Path(ready_path).touch()
    return False
def reconfigure(*args):
    if '--shell' in sys.argv:
        (playing_file.parent/'reconfigure').touch()
    Gtk.main_quit()
window.get_screen().connect('monitors-changed',reconfigure)
if not secondary:start()
animation=effects.Motion(geo,background_surface,screen)
playing_file=Path(os.environ.get('XDG_STATE_HOME',Path.home()/'.local/state'))/'nova-os'/('playing-'+str(os.getpid()))
if '--shell' in sys.argv:
    if not secondary:
        def switch_desktops(source,old):
            if gaming or animation.locked:return
            animation.switch(source,old)
            if not Gio.Settings.new('org.cinnamon.muffin').get_boolean('workspaces-only-on-primary'):
                for view in globals().get('other_outputs',[]):
                    # Secondary desktops use the low-cost cube without pixel readbacks.
                    view.animation.battery=True
                    view.animation.switch(source,old)
        screen.connect('active-workspace-changed',switch_desktops)
        screen.connect('window-opened',watch_window)
        screen.connect('window-closed',forget_window)
        for win in screen.get_windows():watch_window(None,win)
        GLib.idle_add(update_targets)
    session_bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
    session_bus.signal_subscribe('org.cinnamon.ScreenSaver','org.cinnamon.ScreenSaver','ActiveChanged',
        '/org/cinnamon/ScreenSaver',None,Gio.DBusSignalFlags.NONE,lambda *args:animation.lock_changed(args[5]))
def monitor_policy():
    global gaming,on_battery,covered,charge,charge_since
    was_covered=covered
    reading=battery_reader.sample()
    if reading[0]!=charge[0]:charge_since=time.monotonic()
    charge=reading
    if battery_dialog:battery_dialog.update_battery()
    on_battery=charge[0] in ('battery','draining')
    animation.battery=on_battery
    d['on_battery']=on_battery
    extra=globals().get('other_outputs',[])
    for view in extra:
        view.covered=False
        view.on_battery=on_battery
    covered=False;game=None;local_game=None
    current=screen.get_active_workspace()
    enabled=config.get('gaming',True)
    for win in screen.get_windows_stacked():
        if win.is_skip_tasklist() or win.get_pid()==os.getpid():continue
        x,y,w,h=win.get_geometry()
        local=geo.x<=x+w/2<geo.x+width and geo.y<=y+h/2<geo.y+height
        visible=current and win.is_visible_on_workspace(current) and not win.is_minimized()
        if visible and (win.is_fullscreen() or win.is_maximized()):
            if local:covered=True
            for view in extra:
                g=view.geo
                if g.x<=x+w/2<g.x+g.width and g.y<=y+h/2<g.y+g.height:view.covered=True
        if enabled and runtime.game_process(win.get_pid(),config.get('games',[])):
            game=win
            if local and visible:local_game=win
    d['hidden']=animation.locked or (covered and not quick)
    if was_covered and not covered:window.queue_draw()
    if gaming!=bool(game):
        gaming=bool(game);animation.gaming=gaming;sync_theme()
        for view in extra:
            view.gaming=view.animation.gaming=gaming
            view.window.queue_draw()
        d['gaming']=gaming;window.queue_draw()
        if '--shell' in sys.argv:
            if gaming:playing_file.touch()
            else:playing_file.unlink(missing_ok=True)
    animation.overlay(local_game.get_xid() if local_game and config.get('hud') else None,d)
last_road=last_panel=last_sky=0
def scenery_frame():
    global last_scene,last_road,last_panel,last_sky
    now=time.monotonic()
    active=not (gaming or animation.locked)
    landscape=scene_key!='city'
    if active and landscape and not covered and config.get('live',True):
        if now-last_scene>=(.23 if on_battery else .115):
            last_scene=now
            # Most motion is between the widgets and Dock. Refresh the edges
            # on a slower cadence on battery, including snow and foreground petals.
            if now-last_sky<.5:
                window.queue_draw_area(0,int(height*.18),width,math.ceil(height*.65))
            else:
                last_sky=now
                window.queue_draw()
    elif active and not covered and config.get('live',True):
        # Fast local motion, slower parallax. Share the same clock so large
        # repaints replace, rather than duplicate, a pending wheel update.
        top=geo.y-window.get_position()[1]
        road_due=now-last_road>=(.18 if on_battery else .09)
        scene_due=now-last_scene>=(.36 if on_battery else .185)
        if road_due:
            last_road=now
            window.queue_draw_area(0,int(height*797/941+top),width,math.ceil(height*144/941)+2)
        if scene_due:
            last_scene=now
            # Include the sky above the skyline on its own cadence.
            if now-last_sky>=(.7 if on_battery else .35):
                last_sky=now
                window.queue_draw_area(0,0,width,math.ceil(height*.85+top)+1)
            else:
                window.queue_draw_area(0,int(height*.23+top),width,math.ceil(height*.62)+1)
        if on_battery and not scene_due and not road_due:
            for x,y,w,h in ((855,721,25,56),(1002,720,42,75)):
                window.queue_draw_area(int(width*x/1672),int(height*y/941+top),
                                       math.ceil(width*w/1672)+2,math.ceil(height*h/941)+2)
        elif not scene_due or not road_due:
            window.queue_draw_area(int(width*760/1672),int(height*654/941+top),
                                   math.ceil(width*546/1672)+2,math.ceil(height*191/941)+2)
    if active:
        for view in globals().get('other_outputs',[]):
            if view.covered or view.animation.locked or not view.config.get('live',True):continue
            if landscape:
                if now-view.last_scene>=(.30 if on_battery else .16):
                    view.last_scene=now
                    view.window.queue_draw()
            elif now-view.last_scene>=(.36 if on_battery else .185):
                view.last_scene=view.last_road=now
                view.window.queue_draw()
            else:
                view.window.queue_draw_area(int(view.width*.45),int(view.height*.69),
                                            math.ceil(view.width*.34),math.ceil(view.height*.21))
    if active and quick and not inbox.visible and not devices.kind and now-last_panel>.115:
        last_panel=now
        layers['quick'].queue_draw()
    visible=any(not view.covered and view.config.get('live',True)
                for view in globals().get('other_outputs',[]))
    idle=not visible and (covered or not config.get('live',True))
    delay=400 if not active or (idle and not quick) else 120 if idle else 62 if on_battery else 48
    if landscape and not idle and active:delay=280 if on_battery else 190
    GLib.timeout_add(delay,scenery_frame)
    return False
if not secondary:GLib.timeout_add(42,scenery_frame)
last_logo=last_charge_frame=0
def orbit_frame():
    global last_logo,last_charge_frame
    now=time.monotonic()
    if gaming or animation.locked:return True
    recent=now-charge_since<3 and charge[0]!='ac'
    if (recent or charge[0]=='charging') and now-last_charge_frame>=(.072 if recent else .115):
        last_charge_frame=now
        layers['top'].queue_draw_area(int(530*scale),0,math.ceil(158*scale),math.ceil(35*scale))
    elif now-last_logo>=(.115 if on_battery else .035):
        last_logo=now
        layers['top'].queue_draw_area(0,0,math.ceil(130*scale),math.ceil(35*scale))
    return True
if not secondary:GLib.timeout_add(60,orbit_frame)
def wave_frame():
    if d.get('playing') and not gaming and not animation.locked and (quick or not covered):
        if not quick:
            window.queue_draw_area(int(997*scale),int((max(37,min(108,H-570))+341)*scale+geo.y-window.get_position()[1]),int(117*scale),math.ceil(19*scale))
        if quick and not inbox.visible:layers['quick'].queue_draw_area(int(78*scale),int(342*scale),int(117*scale),int(18*scale))
    return True
if not secondary:
    GLib.timeout_add(80,wave_frame)
    GLib.timeout_add(200,repaint_bar)
GLib.timeout_add(700,reserve)
def adaptive_tick():
    tick()
    GLib.timeout_add(150 if animation.locked else 16 if opened or reveal or pressed_button else 80 if gaming else 40,adaptive_tick)
    return False
GLib.timeout_add(16,adaptive_tick)
idle_memory=runtime.IdleMemory()
def periodic():
    global config
    try:
        newer=json.loads(prefs.read_text())
        if newer!=config:
            config=newer;sync_theme();catalog();window.queue_draw()
            if not secondary:set_scene(config.get('wallpaper','city'))
            if not secondary and '--shell' in sys.argv:GLib.idle_add(update_targets)
    except (OSError,ValueError):pass
    if secondary:return True
    monitor_policy()
    all_hidden=covered and all(view.covered for view in globals().get('other_outputs',[]))
    if idle_memory.due(animation.locked or all_hidden,time.monotonic()):
        icons.clear()
        for view in globals().get('other_outputs',[]):view.icons.clear()
        runtime.trim_unused()
        if runtime.swap_available():
            runtime.pageout_pixels(background_surface)
            if waterfront is not None:runtime.pageout_pixels(waterfront.strip)
    if animation.locked:return True
    if external_display.name and 'external' not in busy_levels:
        shared=Path(GLib.get_user_runtime_dir())/'nova-external-level'
        try:
            output,num=shared.read_text().split()
            if output==external_display.name:external_display.level=int(num)
        except (OSError,ValueError):pass
    if covered or gaming:
        layers['top'].queue_draw()
        if layers['quick'].get_visible():layers['quick'].queue_draw()
        if gaming and not covered:window.queue_draw_area(0,0,width,int(140*scale))
        return True
    if not config.get('live',True):return refresh()
    # Refresh telemetry and the clock without invalidating the whole wallpaper.
    layers['top'].queue_draw()
    window.queue_draw_area(0,0,width,math.ceil(170*scale))
    if not quick:
        window.queue_draw_area(int(919*scale),int((max(37,min(108,H-570))-1)*scale+geo.y-window.get_position()[1]),
                               math.ceil(272*scale),math.ceil(516*scale))
    else:layers['quick'].queue_draw()
    return True
GLib.timeout_add_seconds(1,periodic)

def attach_outputs():
    import importlib.util
    outputs=[]
    for index,path in json.loads(os.environ.get('NOVA_SECONDARY','[]')):
        spec=importlib.util.spec_from_file_location(f'nova_output_{index}',__file__)
        view=importlib.util.module_from_spec(spec)
        view.output_index=index
        view.ready_path=path
        view.secondary=True
        view.background_surface=background_surface
        view.scene_cache=scene_cache
        view.main_picker=pick_scene
        spec.loader.exec_module(view)
        outputs.append(view)
    return outputs

if __name__=='__main__':
    other_outputs=attach_outputs() if '--shell' in sys.argv else []
    GLib.timeout_add_seconds(10,runtime.trim_unused)
    Gtk.main()
