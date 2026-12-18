"""Only desktop Notify calls. Keep at most 50 items in memory."""
from collections import deque
from datetime import datetime
import html,re
import dbus
from dbus.mainloop.glib import DBusGMainLoop

class Inbox:
    def __init__(self):
        self.items=deque(maxlen=50)
        self.unread=self.page=0
        self.online=False
        self.visible=False
    def start(self):
        try:
            self.bus=dbus.SessionBus(private=True,mainloop=DBusGMainLoop())
            self.bus.add_message_filter(self.receive)
            rule="type='method_call',interface='org.freedesktop.Notifications',member='Notify',path='/org/freedesktop/Notifications'"
            self.bus.call_blocking('org.freedesktop.DBus','/org/freedesktop/DBus',
                'org.freedesktop.DBus.Monitoring','BecomeMonitor','asu',([rule],0),timeout=2)
            self.online=True
        except dbus.DBusException:
            self.online=False
    def receive(self,conn,msg):
        if msg.get_interface()!='org.freedesktop.Notifications' or msg.get_member()!='Notify':return
        args=msg.get_args_list(byte_arrays=True)
        if len(args)!=8:return
        app,_,_,title,body,_,hints,_=args
        if hints.get('transient') or hints.get('category')=='device':return
        self.add(app,title,body)
        return dbus.lowlevel.HANDLER_RESULT_HANDLED
    def add(self,app,title,body):
        def clean(s):return ' '.join(html.unescape(re.sub('<[^>]*>','',str(s)[:500])).split())
        self.items.appendleft((datetime.now().strftime('%H:%M'),clean(app),clean(title),clean(body)))
        if not self.visible:self.unread=min(len(self.items),self.unread+1)
    def clear(self):
        self.items.clear()
        self.unread=self.page=0
    def move(self,n):
        self.page=max(0,min(self.page+n,(len(self.items)-1)//4))
