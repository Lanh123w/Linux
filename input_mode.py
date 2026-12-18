"""One input policy per NOVA login. No key logging or per-window switches."""
from gi.repository import GLib
from pathlib import Path
import os,subprocess,time
from system_info import read

flag=Path(GLib.get_user_runtime_dir())/'nova-english'
def desired():
    return 'xkb:us::eng' if flag.exists() else 'Unikey'

def toggle():
    if flag.exists():flag.unlink(missing_ok=True)
    else:flag.touch()
    read('ibus','engine',desired())

class Keyboard:
    def __init__(self):
        self.bus=None
        self.failures=0
        self.retry=0
        flag.unlink(missing_ok=True)
        self.status=Path(GLib.get_user_runtime_dir())/'nova-input'
        self.status.unlink(missing_ok=True)

    def engine(self):
        # The IBus singleton reconnects via the GLib main context after daemon restart.
        context=GLib.MainContext.default()
        for _ in range(16):
            if not context.pending():break
            context.iteration(False)
        try:
            if not self.bus:
                import gi
                gi.require_version('IBus','1.0')
                from gi.repository import IBus
                IBus.init()
                self.bus=IBus.Bus.new()
            if self.bus.is_connected():
                current=self.bus.get_global_engine()
                if current:return current.get_name()
        except (GLib.Error,ValueError,ImportError,RuntimeError):
            self.bus=None
        return read('ibus','engine')

    def sync(self):
        name=self.engine()
        if name!=desired():
            # A new client avoids sending a command over a stale daemon connection.
            read('ibus','engine',desired())
            name=read('ibus','engine')
        if name:
            self.failures=0
        else:
            self.failures+=1
            if self.failures>=3 and time.monotonic()>=self.retry:
                self.retry=time.monotonic()+15
                env=dict(os.environ,IBUS_COMPONENT_PATH='/usr/share/ibus/component:'+str(Path.home()/'.local/share/ibus/component'))
                try:subprocess.run(['ibus-daemon','-dx','--cache=refresh'],env=env,timeout=4,stderr=subprocess.DEVNULL)
                except (OSError,subprocess.SubprocessError):pass
        if not self.status.exists() or self.status.read_text()!=name:
            self.status.write_text(name)

if __name__=='__main__':toggle()
