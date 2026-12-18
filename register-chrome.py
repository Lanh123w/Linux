from pathlib import Path
import json,hashlib,base64,shutil
root=Path(__file__).resolve().parent
key=json.loads((root/'nova-chrome/manifest.json').read_text())['key']
appid=''.join('abcdefghijklmnop'[int(c,16)] for c in hashlib.sha256(base64.b64decode(key)).hexdigest()[:32])
host=Path.home()/'.local/lib/nova-media/chrome_host.py'
host.parent.mkdir(parents=True,exist_ok=True)
shutil.copy2(root/'chrome_host.py',host);host.chmod(0o700)
folder=Path.home()/'.config/google-chrome/NativeMessagingHosts'
folder.mkdir(parents=True,exist_ok=True)
(folder/'os.nova.media.json').write_text(json.dumps(dict(name='os.nova.media',description='NOVA media tab focus',path=str(host),type='stdio',allowed_origins=[f'chrome-extension://{appid}/'])))
print(appid)
