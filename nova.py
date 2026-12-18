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
bg=GdkPixbuf.Pixbuf.new_from_file(str(root/'city.png'))
cyan='48ddff'; violet='af53ff'; white='f4f6ff'; muted='b4bfe4'
icons={}; apps=[]; dock=[]; hits=[]
idx=0; offset=0; reveal=0; quick=False; light=False; query=''; hover=(-1,-1)
screen=Wnck.Screen.get_default()
screen.force_update()
prefs=Path.home()/'.config/nova-os/settings.json'
try: config=json.loads(prefs.read_text())
except (OSError,ValueError): config={}
light=config.get('light',False)
def save():
    prefs.parent.mkdir(parents=True,exist_ok=True)
    config.pop("first_run",None)
    config.update(light=light,order=[a.get_id() for a in dock])
    tmp=prefs.with_suffix('.'+str(os.getpid()))
    tmp.write_text(json.dumps(config))
    tmp.replace(prefs)
    sync_theme()
palettes=[('Nebula','48ddff','af53ff'),('Aurora','46ffd5','4894ff'),('Sakura','ff93d4','eb58ff'),('Solar','ffcc60','ff693f')]
def sync_theme():
    global cyan,violet,light
    _,cyan,violet=palettes[config.get('palette',0)%len(palettes)]
    light=config.get('light',False)
def preferences():
    global quick
    quick=False
    layers['quick'].hide()
    dialog=Gtk.Dialog(title='NOVA • Cá nhân hóa',transient_for=window,modal=True)
    dialog.add_buttons('Hủy',Gtk.ResponseType.CANCEL,'Lưu trên cả hai màn hình',Gtk.ResponseType.OK)
    content=dialog.get_content_area()
    content.set_spacing(14);content.set_border_width(22)
    choice=Gtk.ComboBoxText()
    for name,*_ in palettes:choice.append_text(name)
    choice.set_active(config.get('palette',0))
    speed=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,50,180,10)
    speed.set_value(config.get('speed',100))
    live=Gtk.CheckButton(label='Ánh sáng thay đổi theo giờ')
    live.set_active(config.get('live',True))
    for item in [Gtk.Label(label='Màu neon'),choice,Gtk.Label(label='Tốc độ launcher (%)'),speed,live]:content.add(item)
    dialog.show_all()
    if dialog.run()==Gtk.ResponseType.OK:
        config.update(palette=choice.get_active(),speed=int(speed.get_value()),live=live.get_active())
        save()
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
def color(hex,alpha=1):
    c.set_source_rgba(*[int(hex[i:i+2],16)/255 for i in (0,2,4)],alpha)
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
def txt(x,y,s,size=12,col=white,bold=False,center=False,limit=999):
    c.select_font_face('DejaVu Sans',0,int(bold));c.set_font_size(size)
    s=str(s)
    if c.text_extents(s).width>limit:
        while s and c.text_extents(s+'…').width>limit:s=s[:-1]
        s+='…'
    if light:
        col={white:'101d3b',muted:'455879',cyan:'005693',violet:'6227ac','78deff':'04589b','c5a6ff':'58239a','ff899f':'ab143a','ffc34d':'ad5600'}.get(col,col)
    color(col);c.move_to(x-c.text_extents(s).x_advance/2 if center else x,y);c.show_text(s)
def arc(x,y,r,start,end,col,w=2,alpha=1):
    c.new_path();c.arc(x,y,r,start,end);color(col,alpha);c.set_line_width(w);c.stroke()
def icon(app,x,y,size):
    key=(str(app) if isinstance(app,str) else app.get_id(),size)
    if key not in icons:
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
    inbox.visible=False
    quick=not quick
    if quick: close_menu()
def mode():
    global light
    light=not light;save();refresh()
def draw(widget,ctx):
    global c,W,H
    global hits
    c=ctx;hits=regions.setdefault(widget,[]);hits.clear()
    W=1200;H=height*1200/width
    c.scale(width/W,width/W)
    if widget in layers.values():
        c.set_operator(cairo.OPERATOR_CLEAR);c.paint();c.set_operator(cairo.OPERATOR_OVER)
    else:
        c.save();c.scale(W/bg.get_width(),H/bg.get_height());Gdk.cairo_set_source_pixbuf(c,bg,0,0);c.paint();c.restore()
    now=datetime.datetime.now()
    if widget not in layers.values() and config.get('live',True):
        color('180a45',.045*(1+cos(now.hour*pi/12)));c.paint()
        phase=time.monotonic()%15
        if phase<2:
            x=580-135*phase;y=171+38*phase
            for j in range(14):
                line([(x+4*j,y-1.12*j),(x+4*j+4,y-1.12*j-1.12)],cyan,1.3,(1-j/14)*sin(phase*pi/2))
    active=screen.get_active_workspace()
    n=active.get_number() if active else 0
    box(0,0,W,35,0,'030720',.96)
    box(17,6,23,23,11,'5213bd',1,violet);txt(22,23,'N',15,white,True);txt(46,22,'NOVA',14,white,True);txt(94,22,'OS',14,violet,True)
    line([(135,9),(135,27)],violet,2);txt(155,22,'Workspace  '+str(n+1)+'   ⌄',11)
    txt(303,22,'▤   Cửa sổ',11,muted)
    hit(286,0,115,35,overview)
    hit(133,0,150,35,lambda:workspace((n+1)%max(1,screen.get_workspace_count())))
    for i,name in enumerate(['network-wireless' if d.get('wifi') else 'network-offline','bluetooth' if d.get('bt') else 'bluetooth-disabled','preferences-system-notifications','audio-volume-high']):
        icon(name,850+30*i,17,17)
    txt(960,22,d.get('battery','')+'%' if d.get('battery') else 'AC',11)
    icon('battery-full',1000,17,18)
    txt(1022,22,now.strftime('%d/%m/%Y   %H:%M:%S'),11)
    txt(1168,23,'⌄',18);hit(1155,0,45,35,settings);hit(810,0,345,35,settings)
    hit(898,0,25,35,notifications)
    hit(1012,0,140,35,lambda:external('gnome-calendar'))
    txt(401,22,'Tệp',11,muted)
    txt(444,22,'Tìm nhanh',10,cyan)
    hit(440,0,68,35,assistant)
    if (Path(GLib.get_user_runtime_dir())/'nova-recording').exists():
        txt(697,22,'● REC',10,'ff528a',True)
    txt(737,22,'Khóa',11,muted)
    hit(721,0,60,35,lambda:external('cinnamon-screensaver-command','--lock'))
    hit(395,0,50,35,lambda:external(sys.executable,'-B',str(root/'explorer.py')))
    hit(0,0,125,35,preferences)
    if inbox.unread:box(913,6,7,7,3,violet,1)
    c.save();c.translate(-67,0)
    for w in [14,8,4]:arc(132,105,58,pi/2,3*pi/2,cyan,w,.08)
    box(74,47,116,116,58)
    arc(132,105,58,pi/2,pi,cyan,3);arc(132,105,58,pi,1.5*pi,violet,3)
    txt(132,106,now.strftime('%H:%M'),27,white,False,True)
    txt(132,125,['Thứ Hai','Thứ Ba','Thứ Tư','Thứ Năm','Thứ Sáu','Thứ Bảy','Chủ Nhật'][now.weekday()],11,white,False,True)
    txt(132,140,now.strftime('%d/%m/%Y'),10,muted,False,True)
    for x,w in [(209,140),(360,344),(714,139),(865,116)]:box(x,51,w,106)
    box(223,77,35,35,17,'888dff',1);txt(225,110,'☁',48)
    txt(283,100,d.get('weather','— °C'),19);txt(225,141,'•  TP. Hồ Chí Minh',11)
    for i,(name,col) in enumerate(zip(['CPU',d.get('gpu_label','GPU'),'RAM'],[cyan,violet,cyan])):
        x=398+i*103;v=d.get('nums',[None]*3)[i]
        arc(x,90,18,0,2*pi,'354069',6);arc(x,90,18,-pi/2,-pi/2+(v or 0)*pi/50,col,6)
        txt(x+27,79,name,10);txt(x+27,104,str(v)+'%' if v!=None else ('Ngủ' if i==1 and 'ngủ' in d.get('discrete','') else '—'),15)
        h=list(history[i]);line([(x-20+j*2,144-k*.3) for j,k in enumerate(h)],col,1.3)
    for i,path in enumerate(['/',str(Path.home())]):
        y=75+i*45;disk=shutil.disk_usage(path)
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
    y=H-36;length=(len(dock)+2)*55+25;left=(1200-length)/2
    box(left,y-32,length,60,22,'101639',.88)
    line([(left+20,y+28),(left+82,y+28)],cyan,2);line([(left+length-82,y+28),(left+length-20,y+28)],violet,2)
    running=[w.get_class_group_name().lower() for w in screen.get_windows() if not w.is_skip_tasklist() and w.get_class_group_name()]
    for i,a in enumerate([None]+dock+['user-trash']):
        x=left+40+55*i;big=abs(hover[0]-x)<26 and abs(hover[1]-y)<32
        if a is None:
            for u in [-1,0,1]:
                for v in [-1,0,1]:box(x+u*8-2,y+v*8-2,4,4,1,muted)
            fn=open_menu
        elif isinstance(a,str):icon(a,x,y,34);fn=lambda:run('gio','open','trash:///')
        else:
            icon(a,x,y-8 if big else y,48 if big else 34)
            if big:
                box(x-85,y-74,170,27,8);txt(x,y-56,a.get_display_name(),11,white,False,True,155)
            if any(k and k in a.get_id().lower() for k in running):arc(x,y+22,2,0,2*pi,cyan,2)
            fn=lambda a=a:activate(a)
        hit(x-27,y-32,54,62,fn)
    for j in range(min(screen.get_workspace_count(),5)):
        x=1148-j*36;box(x,H-46,31,30,7,'631ab3' if j==n else '111535');txt(x+15,H-26,j+1,12,white,False,True);hit(x,H-46,31,30,lambda j=j:workspace(j))
    if widget is not None and widget is globals().get('window'):
        panel()
    if quick and (widget is None or widget is layers.get("quick")):
        if inbox.visible:draw_inbox()
        else:panel()
    if reveal and (widget is None or widget is layers.get("wheel")):wheel()
    else:line([(2,H/2-34),(2,H/2+34)],cyan,3)
def notifications():
    global quick
    close_menu()
    quick=True
    inbox.visible=True
    inbox.unread=inbox.page=0
def draw_inbox():
    y=max(37,min(108,H-570))
    box(920,y,270,368,17,alpha=.98)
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

def panel():
    c.save();y=max(37,min(108,H-570));c.translate(920,y)
    box(0,0,270,514,17,alpha=.95)
    txt(17,31,'✦',20,violet);txt(42,29,'Quick Settings',13,white,True);txt(237,30,'⚙',20)
    hit(1145,y,65,46,preferences)
    txt(179,30,'DND' if not Gio.Settings.new('org.cinnamon.desktop.notifications').get_boolean('display-notifications') else 'Im lặng',10,cyan)
    hit(1090,y,55,42,dnd)
    for i,(name,on,mark,fn) in enumerate([
        ('Wi-Fi',d.get('wifi'),'◉',lambda:run('nmcli','radio','wifi','off' if d.get('wifi') else 'on')),
        ('Bluetooth',d.get('bt'),'B',lambda:run('bluetoothctl','power','off' if d.get('bt') else 'on')),
        ('Kính tối' if light else 'Kính sáng',light,'☾' if light else '☀',mode),
        ('Máy bay',flight is not None,'✈',airplane)]):
        x=40+63*i;box(x-19,51,38,38,19,'145cff' if on else '242b50')
        txt(x,77,mark,21,white,False,True);txt(x,108,name,10,white,False,True)
        if i<2:txt(x,123,'Đã bật' if on else 'Đã tắt',9,muted,False,True)
        hit(920+x-30,y+44,60,76,fn)
    for i,key in enumerate(['bright','volume']):
        v=d.get(key);b=154+i*37
        txt(17,b+6,['☀','♫'][i],20,white if i else 'ffc34d')
        line([(48,b),(220,b)],'333957',5)
        if v!=None:
            x=48+min(v,100)*1.72;line([(48,b),(x,b)],'425eff',5);box(x-6,b-6,12,12,6,white,1,violet)
        txt(228,b+4,str(v)+'%' if v!=None else '—',11)
        hit(968,y+b-15,172,30,key)
    for i,(name,fn) in enumerate([('Thông báo'+(' · '+str(inbox.unread) if inbox.unread else ''),notifications),('Pin tiết kiệm' if not d.get('save') else '✓ Tiết kiệm',lambda:fan_control('balanced' if d.get('save') else 'power-saver'))]):
        box(14+124*i,216,117,39,10,'20274c');txt(72+124*i,240,name,12,white,False,True);hit(934+124*i,y+216,117,39,fn)
    box(14,265,242,97)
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
    txt(144,379,' / '.join(d.get('fans',[]))+' RPM' if d.get('fans') else '',9,muted,False,False,106)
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
            if 'chrom' in t[0][0].lower():
                from chrome_host import focus
                if focus(t[0][2],d.get('playing')):return
                external('notify-send','NOVA','Không xác định được tab. Kiểm tra tiện ích NOVA trong Chrome.')
            else:
                import dbus
                bus=dbus.SessionBus(private=True)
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
def motion(w,e):
    global scrub
    if scrub:
        scrub=(scrub[0],fraction(e))
        repaint_bar()
def repaint_bar():
    if scrub or d.get('timeline',('',0,0,0,0))[4]:
        window.queue_draw_area(round(936*scale),round((max(37,min(108,H-570))+290)*scale),round(238*scale),round(37*scale))
        if quick:layers['quick'].queue_draw_area(int(18*scale),int(325*scale),int(238*scale),int(36*scale))
    return True
def commit_seek(target):
    try:player(seek=target)
    except Exception:GLib.idle_add(message,'Trình phát không cho tua')
    GLib.idle_add(refresh_once)
def refresh_once():
    refresh()
    return False
def wheel():
    c.save();cy=H*.514;c.translate((reveal-1)*290,cy)
    r=min(211,H*.31)
    c.new_path();c.arc(-43,0,r,-pi/2,pi/2);color('eaf0ff' if light else '080c29',.94);c.fill()
    for radius in [r,r-77]:
        for w,alpha in [(18,.07),(9,.17),(2,1)]:
            arc(-43,0,radius,-pi/2,0,violet,w,alpha);arc(-43,0,radius,0,pi/2,cyan,w,alpha)
    pool=filtered()
    txt(8,-22,query or 'TÌM',11,cyan,True,False,65)
    txt(8,54,groups[group][0]+' ›',10,white)
    hit(0,cy+44,75,29,next_group)
    txt(9,7,'‹',24);txt(8,28,f'{idx+1 if pool else 0}/{len(pool)}',10)
    hit(0,cy-44,65,88,close_menu)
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
        icon(a,x,y,40 if not j else 31)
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
    idx=(idx+step)%max(1,len(filtered()));offset=step
def scroll(w,e):
    if w is layers.get('quick') and inbox.visible:
        inbox.move(1 if e.direction==Gdk.ScrollDirection.DOWN else -1);w.queue_draw()
    elif opened:advance(1 if e.direction==Gdk.ScrollDirection.DOWN else -1)
    elif w is layers.get('top'):
        active=screen.get_active_workspace()
        if active:workspace((active.get_number()+(1 if e.direction==Gdk.ScrollDirection.DOWN else -1))%screen.get_workspace_count())
drag=None;press_point=None
def dock_index(e):
    x,y=(e.x_root-geo.x)*1200/width,(e.y_root-geo.y)*1200/width
    k=round((x-600)/55+(len(dock)-1)/2)
    return k if H-68<y<H and 0<=k<len(dock) else None
def press(w,e):
    global drag
    global press_point,scrub
    scrub=None
    if w in (window,layers['quick']) and not inbox.visible and getattr(e,'button',1)==1:
        x=(e.x_root-geo.x)/scale
        y=(e.y_root-geo.y)/scale-max(37,min(108,H-570))
        if 940<=x<=1170 and 327<=y<=359:
            timeline=d.get('timeline')
            if timeline and timeline[2]>0 and timeline[5]:
                scrub=(timeline[0],fraction(e))
                repaint_bar()
            return
    press_point=(e.x_root,e.y_root)
    drag=dock_index(e)
def click(w,e):
    global drag,scrub
    if scrub:
        target=(scrub[0],fraction(e))
        scrub=None
        threading.Thread(target=commit_seek,args=(target,),daemon=True).start()
        return
    if w is window and getattr(e,'button',1)==3 and press_point:
        dx=e.x_root-press_point[0]
        if abs(dx)>100*scale:
            ws=screen.get_active_workspace()
            if ws:workspace((ws.get_number()+(1 if dx<0 else -1))%screen.get_workspace_count())
        else:preferences()
        return
    if w is layers.get('wheel') and press_point and e.y_root>geo.y+height-75*scale:
        pool=filtered()
        if pool:pin(pool[idx%len(pool)])
        close_menu();refresh();return
    if getattr(e,'button',1)==3 and w is layers.get('wheel'):
        pool=filtered()
        if pool:pin(pool[idx%len(pool)])
        refresh();return
    end=dock_index(e)
    if drag is not None and end is not None and end!=drag:
        dock.insert(end,dock.pop(drag));drag=None;save();refresh();return
    global quick
    x,y=(e.x_root-geo.x)*1200/width,(e.y_root-geo.y)*1200/width
    for a,b,l,h,fn in reversed(regions.get(w,[])):
        if a<=x<a+l and b<=y<b+h:
            if isinstance(fn,str):
                v=str(max(1,round((x-a)*100/l)))+'%'
                if fn=='bright':run(*power,brightness+'SetPercentage',v[:-1])
                else:run('pactl','set-sink-volume','@DEFAULT_SINK@',v)
            else:fn()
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
    _,px,py=pointer.get_position()
    x,y=(px-geo.x)*1200/width,(py-geo.y)*1200/width
    old=hover;hover=(x,y)
    if 0<=x<9 and 0<=y<H and not opened and (old[0]>=9 or old[0]<0):open_menu()
    if opened and old!=hover and (x>344 or x<0) and 0<=old[0]<=344:
        if not layers['wheel'].get_window() or not (layers['wheel'].get_window().get_device_position(pointer)[3] & Gdk.ModifierType.BUTTON1_MASK):close_menu()
    if 1185<x<1200 and 0<=y<8 and not quick and old[1]>=8:settings()
    if quick and not scrub and old!=hover and (x<0 or x>1200 or y<0 or y>H):quick=False
    if not quick:inbox.visible=False
    if layers:
        layers['quick'].set_visible(quick)
        layers['wheel'].set_visible(opened or reveal>0)
        if 0<x<1200 and H-6<y<H:layers['dock'].show()
        elif y<H-118 or x<0 or x>1200:layers['dock'].hide()
    anim=reveal!=int(opened) or offset!=0
    reveal=max(0,min(1,reveal+(.115 if opened else -.115)*config.get('speed',100)/100))
    offset=offset*.7 if abs(offset)>.02 else 0
    if anim:layers['wheel'].queue_draw()
    if old!=hover and (y>H-90 or old[1]>H-90):
        window.queue_draw_area(0,int(height-width*.17),width,int(width*.18))
        layers['dock'].queue_draw()
    return True
display=Gdk.Display.get_default()
monitor=display.get_monitor(int(os.environ['NOVA_MONITOR'])) if 'NOVA_MONITOR' in os.environ else display.get_primary_monitor()
geo=monitor.get_geometry()
pointer=display.get_default_seat().get_pointer()
width,height=geo.width,geo.height
regions={};layers={}
def media(cmd):
    def worker():
        try:player({'play-pause':'PlayPause','previous':'Previous','next':'Next'}[cmd])
        except Exception:GLib.idle_add(message,'Không có trình phát tương thích')
    threading.Thread(target=worker,daemon=True).start()
def activate(app):
    for win in reversed(screen.get_windows_stacked()):
        name=(win.get_class_group_name() or '').lower()
        if name and not win.is_skip_tasklist() and name in app.get_id().lower():
            ws=win.get_workspace()
            if ws:ws.activate(Gtk.get_current_event_time())
            win.activate(Gtk.get_current_event_time())
            return
    launch(app)
if '--preview' in sys.argv:
    width,height=1600,900
    quick=True;reveal=1
    start();time.sleep(5)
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
    win.add_events(Gdk.EventMask.BUTTON1_MOTION_MASK|Gdk.EventMask.SCROLL_MASK|Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK)
    def paint(widget,ctx):
        ctx.translate(-left,geo.y-widget.get_position()[1] if name=='Desktop' else -top)
        draw(widget,ctx)
    for event,fn in [('draw',paint),('motion-notify-event',motion),('scroll-event',scroll),('button-press-event',press),('button-release-event',click),('key-press-event',key),('destroy',Gtk.main_quit)]:win.connect(event,fn)
    return win
window=pane('Desktop',0,35,1200,H-35)
layers['top']=pane('top',0,0,1200,35)
layers['wheel']=pane('wheel',0,H*.514-222,340,444)
layers['quick']=pane('quick',919,max(37,min(108,H-570))-1,272,516)
layers['dock']=pane('dock',190,H-114,820,114)
inbox.start()
window.show();layers['top'].show()
def reserve():
    conn=xd.Display()
    top=conn.create_resource_object('window',layers['top'].get_window().get_xid())
    if geo.y==0:
        top.change_property(conn.intern_atom('_NET_WM_STRUT_PARTIAL'),Xatom.CARDINAL,32,[0,0,round(35*scale),0,0,0,0,0,geo.x,geo.x+width-1,0,0])
    conn.sync();conn.close()
    if regions.get(window) and regions.get(layers['top']) and os.environ.get('NOVA_READY'):
        Path(os.environ['NOVA_READY']).touch()
    return False
window.get_screen().connect('monitors-changed',lambda *args:Gtk.main_quit())
start()
def night_sky():
    if config.get('live',True) and time.monotonic()%15<2.12:
        window.queue_draw_area(round(299*scale),round(115*scale),round(349*scale),round(110*scale))
    return True
GLib.timeout_add(45,night_sky)
def wave_frame():
    if d.get('playing'):
        window.queue_draw_area(int(997*scale),int((max(37,min(108,H-570))+306)*scale),int(117*scale),int(18*scale))
        if quick and not inbox.visible:layers['quick'].queue_draw_area(int(78*scale),int(342*scale),int(117*scale),int(18*scale))
    return True
GLib.timeout_add(50,wave_frame)
GLib.timeout_add(200,repaint_bar)
GLib.timeout_add(700,reserve)
GLib.timeout_add(16,tick)
def periodic():
    global config
    try:
        newer=json.loads(prefs.read_text())
        if newer!=config:
            config=newer;sync_theme();catalog()
    except (OSError,ValueError):pass
    return refresh()
GLib.timeout_add_seconds(1,periodic)
Gtk.main()
