import shutil,sys,shlex,json,os
from gi.repository import Gio
from pathlib import Path
dest=Path.home()/'.local/lib/nova-media/capture.py'
dest.parent.mkdir(parents=True,exist_ok=True)
shutil.copy2(Path(__file__).with_name('capture.py'),dest)
# Mint's sound applet also grabs Super+Shift+S whenever panels reload.
# Move only the conflicting default and remember it for --remove.
sound=Path.home()/'.config/cinnamon/spices/sound@cinnamon.org/sound@cinnamon.org.json'
saved=dest.parent/'sound-key-original'
alternate='<Shift><Super>F12'
if sound.is_file():
    obj=json.loads(sound.read_text())
    old=obj.get('keyOpen',{}).get('value','')
    new=old
    if '--remove' in sys.argv:
        if old==alternate and saved.exists():new=saved.read_text()
    elif old.lower() in ('<shift><super>s','<super><shift>s'):
        saved.write_text(old)
        new=alternate
    if new!=old:
        obj['keyOpen']['value']=new
        temp=sound.with_suffix('.tmp-'+str(os.getpid()))
        temp.write_text(json.dumps(obj,ensure_ascii=False,indent=4)+'\n')
        temp.chmod(sound.stat().st_mode & 0o777)
        temp.replace(sound)
        if '--remove' in sys.argv:saved.unlink(missing_ok=True)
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
