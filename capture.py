#!/usr/bin/python3
"""Cinnamon shortcuts. Record only the display containing the pointer."""
import gi,os,sys,subprocess,datetime,fcntl,signal,time
from pathlib import Path
gi.require_version('Gdk','3.0')
gi.require_version('Gst','1.0')
from gi.repository import Gdk,Gst,GLib
def notify(text):
    subprocess.Popen(['notify-send','-a','NOVA','NOVA',text])
def target(kind,ext):
    folder=Path(GLib.get_user_special_dir(kind) or str(Path.home()))/'NOVA'
    folder.mkdir(exist_ok=True,parents=True)
    return folder/datetime.datetime.now().strftime('NOVA-%Y%m%d-%H%M%S-%f.'+ext)
def screenshot():
    path=target(GLib.UserDirectory.DIRECTORY_PICTURES,'png')
    subprocess.run(['gnome-screenshot','-a','-f',str(path)])
    if path.exists():notify('Đã lưu ảnh tại '+str(path))
def record(test=False):
    runtime=Path(GLib.get_user_runtime_dir())
    flag=runtime/'nova-recording'
    stop=runtime/'nova-stop-recording'
    lock=open(runtime/'nova-rec.lock','a+')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        if not test:stop.touch()
        return
    stop.unlink(missing_ok=True)
    Gst.init(None)
    display=Gdk.Display.get_default()
    _,x,y=display.get_default_seat().get_pointer().get_position()
    rect=display.get_monitor_at_point(x,y).get_geometry()
    if test:
        source='videotestsrc is-live=true num-buffers=25 ! video/x-raw,width=640,height=360'
        path=Path(sys.argv[2]).resolve()
    else:
        source=f'ximagesrc use-damage=false show-pointer=true startx={rect.x} starty={rect.y} endx={rect.x+rect.width-1} endy={rect.y+rect.height-1}'
        path=target(GLib.UserDirectory.DIRECTORY_VIDEOS,'webm')
    pipeline=Gst.parse_launch(source+' ! videoconvert ! video/x-raw,format=I420,framerate=25/1 ! queue max-size-buffers=4 leaky=downstream ! vp8enc deadline=1 cpu-used=8 threads=6 target-bitrate=6500000 keyframe-max-dist=75 ! webmmux ! filesink name=out')
    pipeline.get_by_name('out').set_property('location',str(path))
    bus=pipeline.get_bus()
    for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,lambda *_:stop.touch())
    try:
        pipeline.set_state(Gst.State.PLAYING)
        if not test:
            flag.write_text(str(time.time()))
            notify('Đang quay màn hình dưới con trỏ, không thu âm. Super + Shift + R để dừng.')
        ending=None
        while True:
            if stop.exists() and not ending:
                pipeline.send_event(Gst.Event.new_eos());ending=time.monotonic()
            if ending and time.monotonic()-ending>15:raise RuntimeError('Quá thời gian lưu')
            msg=bus.timed_pop_filtered(150*Gst.MSECOND,Gst.MessageType.EOS|Gst.MessageType.ERROR)
            if msg:
                if msg.type==Gst.MessageType.ERROR:raise RuntimeError(msg.parse_error()[0].message)
                break
        if not test:notify('Đã lưu video tại '+str(path))
    finally:
        pipeline.set_state(Gst.State.NULL)
        flag.unlink(missing_ok=True);stop.unlink(missing_ok=True)
if __name__=='__main__':
    try:
        if sys.argv[1]=='shot':screenshot()
        elif sys.argv[1] in ('record','test'):record(sys.argv[1]=='test')
    except Exception as exc:
        if sys.argv[1]!='test':notify('Không thể ghi hình: '+str(exc))
        raise
