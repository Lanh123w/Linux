from pathlib import Path
import json,hashlib,base64,shutil
root=Path(__file__).resolve().parent
key=json.loads((root/'nova-chrome/manifest.json').read_text())['key']
appid=''.join('abcdefghijklmnop'[int(c,16)] for c in hashlib.sha256(base64.b64decode(key)).hexdigest()[:32])
host=Path.home()/'.local/lib/nova-media/chrome_host.py'
host.parent.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'chrome_host.py',host);host.chmod(0o700)
for browser in ('google-chrome','coccoc-browser'):
    folder=Path.home()/'.config'/browser/'NativeMessagingHosts'
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'os.nova.media.json').write_text(json.dumps(dict(name='os.nova.media',description='NOVA media tab focus',path=str(host),type='stdio',allowed_origins=[f'chrome-extension://{appid}/'])))
print(appid)

# Use a per-user launcher so the native bridge is available on first launch.
extension=Path.home()/'.local/share/nova-chrome'
extension.mkdir(parents=True,exist_ok=True)
for filename in ('manifest.json','worker.js'):
    shutil.copy2(root/'nova-chrome'/filename,extension/filename)
source=Path('/usr/share/applications/coccoc-browser.desktop')
launcher=Path.home()/'.local/share/applications'/source.name
if source.exists():
    launcher.parent.mkdir(parents=True,exist_ok=True)
    if launcher.exists() and 'X-Nova-Media=true' not in launcher.read_text():
        print('Giữ lối tắt Cốc Cốc tùy chỉnh. Nạp tiện ích NOVA thủ công nếu cần.')
    else:
        original=source.read_text()
        cmd='Exec=/usr/bin/coccoc-browser-stable'
        updated=original.replace(cmd,cmd+' "--load-extension='+str(extension)+'"')
        launcher.write_text(updated.replace('[Desktop Entry]','[Desktop Entry]\nX-Nova-Media=true',1))
    prefs=Path.home()/'.config/nova-os/settings.json'
    if prefs.exists():
        config=json.loads(prefs.read_text())
        order=config.get('order',[])
        if order and source.name not in order and len(order)<11:
            order.insert(order.index('google-chrome.desktop')+1 if 'google-chrome.desktop' in order else len(order),source.name)
            temp=prefs.with_suffix('.coc.tmp')
            temp.write_text(json.dumps(config))
            temp.replace(prefs)
