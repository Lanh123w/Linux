#!/usr/bin/python3
"""Bridge one local media-focus request to the paired extension."""
import json,os,socket,struct,sys,select,tempfile
from pathlib import Path
def base():
    return Path(os.environ.get('XDG_RUNTIME_DIR',f'/run/user/{os.getuid()}'))
def focus(title,playing,player_pid):
    if not player_pid:return False
    for path in base().glob('nova-tab-*.sock'):
        try:
            # Chromium spawns this host directly. Only query the MPRIS owner's browser.
            host_pid=int(path.stem.split('-')[-1])
            status=Path(f'/proc/{host_pid}/status').read_text()
            if f'PPid:\t{int(player_pid)}' not in status.splitlines():continue
            with socket.socket(socket.AF_UNIX) as s:
                s.settimeout(3);s.connect(str(path))
                s.sendall(json.dumps({'title':title[:512],'playing':bool(playing)}).encode()+b'\n')
                if s.recv(8)==b'OK':return True
        except (OSError,ValueError):continue
    return False
def serve():
    path=base()/f'nova-tab-{os.getpid()}.sock'
    os.umask(0o077)
    with socket.socket(socket.AF_UNIX) as sock:
        sock.bind(str(path));sock.listen(4)
        try:
            while True:
                ready,_,_=select.select([sock,sys.stdin],[],[])
                if sys.stdin in ready:break
                client,_=sock.accept()
                with client:
                    client.settimeout(2)
                    try:
                        msg=json.loads(client.makefile('rb').readline(8192))
                        raw=json.dumps(dict(title=str(msg['title'])[:512],playing=bool(msg['playing']))).encode()
                        sys.stdout.buffer.write(struct.pack('=I',len(raw))+raw);sys.stdout.buffer.flush()
                        if not select.select([sys.stdin],[],[],3)[0]:break
                        size=struct.unpack('=I',sys.stdin.buffer.read(4))[0]
                        if size>256:break
                        ok=json.loads(sys.stdin.buffer.read(size)).get('ok')
                        client.sendall(b'OK' if ok else b'NO')
                    except (ValueError,OSError,KeyError):pass
        finally:path.unlink(missing_ok=True)
if __name__=='__main__':serve()
