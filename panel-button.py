from pathlib import Path
import shutil,sys
from gi.repository import Gio
name='nova-switch@nova'
path=Path.home()/'.local/share/cinnamon/applets'/name
s=Gio.Settings.new('org.cinnamon')
lst=list(s.get_strv('enabled-applets'))
if '--remove' in sys.argv:
    s.set_strv('enabled-applets',[x for x in lst if ':'+name+':' not in x])
else:
    shutil.copytree(Path(__file__).parent/name,path,dirs_exist_ok=True)
    if not any(':'+name+':' in x for x in lst):
        i=s.get_int('next-applet-id')
        s.set_int('next-applet-id',i+1)
        lst.append(f'panel1:left:3:{name}:{i}')
        s.set_strv('enabled-applets',lst)
Gio.Settings.sync()
