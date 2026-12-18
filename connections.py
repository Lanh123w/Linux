"""NetworkManager and BlueZ views. Worker threads own their D-Bus connection."""
import dbus,subprocess,time,os,threading
from gi.repository import GLib,Gtk

def cli(*args,secret=None):
    proc=subprocess.run(['nmcli','--wait','25',*args],text=True,capture_output=True,
                        timeout=30,input=(secret or '')+'\n',env=dict(os.environ,LC_ALL='C'))
    if proc.returncode:raise RuntimeError('Không thể kết nối')
    return proc.stdout.strip()

def wifi():
    if cli('radio','wifi')=='disabled':cli('radio','wifi','on')
    result={}
    raw=cli('-t','-e','no','-f','IN-USE,SIGNAL,SECURITY,BSSID,SSID','device','wifi','list','--rescan','yes')
    for row in raw.splitlines():
        fields=row.split(':',9)
        if len(fields)!=10:continue
        used,level,secure,*parts=fields
        name=parts[-1]
        if not name or not level.isdigit():continue
        if name in result and used!='*':continue
        result[name]=(name,'Đã kết nối' if used=='*' else (secure or 'Mở')+'   '+level+'%',
                      ':'.join(parts[:-1]),used=='*',secure)
    return sorted(result.values(),key=lambda r:not r[3])

def blue(path,interface,bus):
    return dbus.Interface(bus.get_object('org.bluez',path),'org.bluez.'+interface)

def bluetooth(publish):
    bus=dbus.SystemBus(private=True)
    def managed():
        return dbus.Interface(bus.get_object('org.bluez','/'),'org.freedesktop.DBus.ObjectManager').GetManagedObjects()
    try:
        adapter=next(p for p,i in managed().items() if 'org.bluez.Adapter1' in i)
        props=dbus.Interface(bus.get_object('org.bluez',adapter),'org.freedesktop.DBus.Properties')
        if not props.Get('org.bluez.Adapter1','Powered'):
            props.Set('org.bluez.Adapter1','Powered',dbus.Boolean(True))
        radio=blue(adapter,'Adapter1',bus)
        radio.StartDiscovery()
        try:
            for n in range(7):
                rows=[]
                for path,interfaces in managed().items():
                    dev=interfaces.get('org.bluez.Device1')
                    if not dev or dev.get('Adapter')!=adapter:continue
                    connected=bool(dev.get('Connected'))
                    paired=bool(dev.get('Paired'))
                    rows.append((str(dev.get('Alias') or dev['Address']),
                                 'Đã kết nối' if connected else 'Đã ghép đôi' if paired else 'Ghép đôi',
                                 str(path),connected,paired))
                rows.sort(key=lambda row:(not row[3],not row[4],row[0]))
                if n==6 or not publish(rows):break
                time.sleep(1)
        finally:radio.StopDiscovery()
        return rows
    finally:bus.close()

def connect_blue(row):
    bus=dbus.SystemBus(private=True)
    try:
        dev=blue(row[2],'Device1',bus)
        if row[3]:dev.Disconnect(timeout=12)
        else:
            if not row[4]:dev.Pair(timeout=55)
            dev.Connect(timeout=20)
    finally:bus.close()

def password(parent,ssid):
    prompt=Gtk.Dialog(title='Wi-Fi • '+ssid,transient_for=parent,modal=True)
    prompt.add_buttons('Hủy',Gtk.ResponseType.CANCEL,'Kết nối',Gtk.ResponseType.OK)
    prompt.set_default_response(Gtk.ResponseType.OK)
    entry=Gtk.Entry(visibility=False,activates_default=True,placeholder_text='Mật khẩu Wi-Fi')
    entry.set_width_chars(32)
    prompt.get_content_area().set_border_width(16)
    prompt.get_content_area().add(entry)
    prompt.show_all()
    result=entry.get_text() if prompt.run()==Gtk.ResponseType.OK else None
    entry.set_text('');prompt.destroy()
    return result

class Devices:
    def __init__(self):
        self.kind=None;self.serial=0;self.rows=[];self.page=0;self.busy=False
    def close(self):
        self.serial+=1;self.kind=None
    def show(self,kind,row=None,secret=None):
        self.serial+=1
        token=self.serial
        self.kind=kind;self.rows=[];self.page=0
        self.busy=row is not None
        self.note='Đang kết nối…' if self.busy else 'Đang quét…'
        def update(rows,note):
            if token==self.serial:
                self.rows=rows;self.note=note;self.busy=False
                self.page=min(self.page,max(0,(len(rows)-1)//7))
        def publish(rows):
            GLib.idle_add(update,rows,'Đang quét…')
            return token==self.serial
        def worker():
            try:
                if row:
                    if kind=='Wi-Fi':
                        cli('--ask','device','wifi','connect',row[2],secret=secret)
                    else:connect_blue(row)
                if token!=self.serial:return
                rows=wifi() if kind=='Wi-Fi' else bluetooth(publish)
                GLib.idle_add(update,rows,str(len(rows))+' thiết bị / mạng' if rows else 'Không tìm thấy')
            except Exception:
                GLib.idle_add(update,[],'Thử lại hoặc mở Cài đặt')
        threading.Thread(target=worker,daemon=True).start()
    def choose(self,row,parent):
        if self.busy:return
        secret=None
        if self.kind=='Wi-Fi':
            if row[3]:return
            if row[4] not in ('','--','OWE'):
                secret=password(parent,row[0])
                if not secret:return
        self.show(self.kind,row,secret)
    def move(self,delta):
        self.page=max(0,min((len(self.rows)-1)//7,self.page+delta))
