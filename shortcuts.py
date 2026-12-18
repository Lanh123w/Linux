import shutil,sys,shlex
from gi.repository import Gio
from pathlib import Path
dest=Path.home()/'.local/lib/nova-media/capture.py'
dest.parent.mkdir(parents=True,exist_ok=True)
shutil.copy2(Path(__file__).with_name('capture.py'),dest)
parent=Gio.Settings.new('org.cinnamon.desktop.keybindings')
lst=list(parent.get_strv('custom-list'))
for action,letter,label in [('shot','s','Chụp vùng'),('record','r','Bắt đầu hoặc dừng quay')]:
    cmd='/usr/bin/python3 -B '+shlex.quote(str(dest))+' '+action
    def binding(name):
        return Gio.Settings.new_with_path('org.cinnamon.desktop.keybindings.custom-keybinding',f'/org/cinnamon/desktop/keybindings/custom-keybindings/{name}/')
    name=next((n for n in lst if binding(n).get_string('command')==cmd),None)
    if '--remove' in sys.argv:
        if name:lst.remove(name)
        continue
    if not name:
        name=next('custom'+str(i) for i in range(901,9999) if 'custom'+str(i) not in lst)
        lst.append(name)
    b=binding(name)
    b.set_string('name','NOVA • '+label)
    b.set_string('command',cmd)
    b.set_strv('binding',['<Super><Shift>'+letter])
parent.set_strv('custom-list',lst)
Gio.Settings.sync()
