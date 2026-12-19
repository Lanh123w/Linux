"""Per-output visual effects for the Cinnamon X11 session."""
import cairo,math,os,time,threading,subprocess,re,select
from pathlib import Path
from gi.repository import Gdk,Gtk,GdkPixbuf,GLib
from Xlib import X,display,error
from Xlib.ext import damage
from PIL import Image,ImageFilter
import aurora
from system_info import read

def blur_region(geo,scale,y):
    # Only keep a reduced, blurred copy while the panel is visible.
    w,h=round(270*scale),round(514*scale)
    p=Gdk.pixbuf_get_from_window(Gdk.get_default_root_window(),
        geo.x+round(920*scale),geo.y+round(y*scale),w,h)
    if not p:return None
    p=p.scale_simple(68,129,GdkPixbuf.InterpType.BILINEAR)
    im=Image.frombytes('RGB',(68,129),p.get_pixels(),'raw','RGB',p.get_rowstride()).filter(ImageFilter.GaussianBlur(5))
    surface=cairo.ImageSurface(cairo.FORMAT_RGB24,68,129)
    surface.get_data()[:]=im.tobytes('raw','BGRX');surface.mark_dirty()
    return surface

class Brightness:
    def __init__(self):
        self.name=None;self.bus=None;self.level=100;self.maximum=100
        threading.Thread(target=self.probe,daemon=True).start()
    def probe(self):
        for path in sorted(Path('/sys/class/drm').glob('card*-*/status')):
            name=path.parent.name.split('-',1)[1]
            if name.startswith(('eDP','LVDS','DSI')) or path.read_text().strip()!='connected':continue
            match=re.fullmatch('i2c-([0-9]+)',(path.parent/'ddc').resolve().name)
            if match:
                value=read('ddcutil','--bus',match[1],'getvcp','10','--terse').split()
                if len(value)>=5 and value[-2].isdigit() and value[-1].isdigit() and int(value[-1]):
                    self.bus=match[1];self.maximum=int(value[-1]);self.level=round(100*int(value[-2])/self.maximum)
            if not self.bus:
                m=re.search('^'+re.escape(name)+r' connected[^\n]*\n(?:(?:[ \t].*)\n)*?\s*Brightness:\s*([0-9.]+)',read('xrandr','--verbose'),re.M)
                if not m:continue
                self.level=round(float(m[1])*100)
            self.name=name;return
    def change(self,value):
        if not self.name:return
        target=max(5 if self.bus else 25,min(100,int(value)))
        cmd=['ddcutil','--bus',self.bus,'setvcp','10',str(round(self.maximum*target/100))] if self.bus else ['xrandr','--output',self.name,'--brightness',str(target/100)]
        # Called by the serialized slider worker, never on the GTK thread.
        subprocess.run(cmd,check=True,timeout=6,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.level=target
        (Path(GLib.get_user_runtime_dir())/'nova-external-level').write_text(f'{self.name} {target}')

def snapshot(win,size):
    """Only request the window's own redirected pixels; never capture unrelated windows."""
    if win.is_minimized():return None
    conn=display.Display()
    try:
        conn.composite_query_version()
        target=conn.create_resource_object('window',win.get_xid())
        pix=target.composite_name_window_pixmap(onerror=lambda *a:True)
        geom=pix.get_geometry()
        if geom.width*geom.height>12000000:return None
        raw=pix.get_image(0,0,geom.width,geom.height,X.ZPixmap,0xffffffff)
        pix.free()
        im=Image.frombytes('RGB',(geom.width,geom.height),raw.data,'raw','BGRX')
        im.thumbnail(size,Image.Resampling.BILINEAR)
        return GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(im.tobytes()),GdkPixbuf.Colorspace.RGB,False,8,im.width,im.height,im.width*3)
    except (error.XError,ValueError,AttributeError,OSError):return None
    finally:conn.close()

def popup(geo):
    w=Gtk.Window(type=Gtk.WindowType.POPUP)
    w.set_accept_focus(False);w.set_app_paintable(True)
    w.set_visual(w.get_screen().get_rgba_visual() or w.get_screen().get_system_visual())
    w.set_keep_above(True);w.move(geo.x,geo.y);w.resize(geo.width,geo.height)
    w.realize();w.input_shape_combine_region(cairo.Region())
    return w

class Motion:
    def __init__(self,geo,bg,screen):
        self.geo=geo;self.bg=bg;self.screen=screen;self.layer=None
        self.last=screen.get_active_workspace()
        self.locked=False;self.gaming=False;self.battery=False;self.fps=None;self.target=None;self.hud=None
    def animate(self,paint,duration):
        if self.gaming or self.locked:return
        if self.layer:self.layer.destroy()
        layer=self.layer=popup(self.geo)
        start=time.monotonic()
        def draw(w,c):
            c.set_operator(cairo.OPERATOR_CLEAR);c.paint();c.set_operator(cairo.OPERATOR_OVER)
            c.scale(self.geo.width/960,self.geo.height/540)
            paint(c,min(1,(time.monotonic()-start)/duration))
        last_frame=0
        def frame(*args):
            nonlocal last_frame
            if self.layer is not layer:return False
            if self.locked or self.gaming or time.monotonic()-start>duration:
                layer.destroy();self.layer=None;return False
            now=time.monotonic()
            if now-last_frame>=1/(32 if self.battery else 64):
                last_frame=now
                layer.queue_draw()
            return True
        layer.connect('draw',draw);layer.add_tick_callback(frame);layer.show()
    def lock_changed(self,*args):
        was=self.locked
        self.locked=args[-1].unpack()[0]
        if self.locked:
            if self.hud:self.hud.hide()
            return
        if not was:return
        def portal(c,p):
            c.translate(480,270)
            for i in range(6):
                r=20+630*p**1.6+i*12
                c.arc(0,0,r,0,2*math.pi)
                c.set_source_rgba(*aurora.rgb('b149ff' if i%2 else '43eaff'),(1-p)*(.88 if i==0 else .3))
                c.set_line_width(2 if i else 6);c.stroke()
            aurora.glow(c,0,0,450,'7343fa',.34*(1-p))
        self.animate(portal,.72)
    def face(self,ws):
        s=cairo.ImageSurface(cairo.FORMAT_RGB24,960,540);c=cairo.Context(s)
        c.save();c.scale(960/self.bg.get_width(),540/self.bg.get_height())
        c.set_source_surface(self.bg);c.paint();c.restore()
        g=self.geo
        c.scale(960/g.width,540/g.height)
        # Bound transient image reads on high-DPI displays. Prioritize visible
        # top windows, then composite in normal stacking order.
        budget=0 if self.battery else 4200000
        visible=[]
        for win in reversed(self.screen.get_windows_stacked()):
            if win.is_skip_tasklist() or win.is_minimized() or not win.is_on_workspace(ws):continue
            x,y,w,h=win.get_geometry();x-=g.x;y-=g.y
            if x+w<=0 or y+h<=0 or x>=g.width or y>=g.height:continue
            capture=0<w*h<=budget and len(visible)<2
            if capture:budget-=w*h
            visible.append((win,x,y,w,h,capture))
            if len(visible)>=8:break
        for win,x,y,w,h,capture in reversed(visible):
            c.save();c.translate(x,y)
            c.set_source_rgba(.04,.06,.18,.95);c.rectangle(0,0,w,h);c.fill()
            shot=snapshot(win,(640,360)) if capture else None
            if shot:
                c.save();c.scale(w/shot.get_width(),h/shot.get_height())
                Gdk.cairo_set_source_pixbuf(c,shot,0,0);c.paint();c.restore()
            icon=win.get_icon() if not shot else None
            if icon:Gdk.cairo_set_source_pixbuf(c,icon,w/2-16,h/2-16);c.paint()
            c.set_source_rgb(.6,.8,1);c.rectangle(0,0,w,h);c.set_line_width(2);c.stroke();c.restore()
        return s
    def switch(self,screen,old):
        new=screen.get_active_workspace()
        if not old or not new or new==old or self.gaming or self.locked:return
        if self.layer:
            self.layer.destroy();self.layer=None
        faces=[self.face(old),self.face(new)]
        strips=24 if self.battery else 48
        step=960/strips
        reverse=new.get_number()<old.get_number()
        def cube(c,p):
            c.set_source_rgb(.018,.021,.08);c.paint()
            angle=(p*p*(3-2*p))*math.pi/2
            if reverse:angle=-angle
            for i,face in enumerate(faces):
                a=angle-i*math.copysign(math.pi/2,-1 if reverse else 1)
                # Perspective projection of adjacent faces sharing one hinge.
                ca,sa=math.cos(a),math.sin(a)
                retreat=.22*math.sin(math.pi*p)
                def project(u):
                    z=1-(ca+u*sa)
                    scale=1/(1+.32*z+retreat)
                    return 480+480*(u*ca-sa)*scale,scale
                x,k=project(-1)
                shade=.45*(1-ca)
                for j in range(strips):
                    end,next_k=project(2*(j+1)/strips-1)
                    if end>x:
                        mid=(k+next_k)*.5
                        c.save();c.translate(x,270*(1-mid));c.scale((end-x+.6)/step,mid)
                        c.rectangle(0,0,step,540);c.clip();c.set_source_surface(face,-step*j,0)
                        c.get_source().set_filter(cairo.FILTER_FAST if self.battery else cairo.FILTER_BILINEAR)
                        c.paint()
                        c.set_source_rgba(.01,.01,.09,shade);c.paint();c.restore()
                    x,k=end,next_k
            hinge,depth=project(-1 if not reverse else 1)
            c.set_source_rgba(.4,.8,1,.65*math.sin(math.pi*p))
            c.set_line_width(1.25);c.move_to(hinge,270*(1-depth));c.line_to(hinge,270*(1+depth));c.stroke()
        self.animate(cube,.26 if self.battery else .34)
    def count(self,target):
        conn=display.Display()
        try:
            conn.damage_query_version()
            win=conn.create_resource_object('window',target)
            ident=win.damage_create(damage.DamageReportNonEmpty)
            conn.flush();frames=0;since=time.monotonic()
            while self.target==target:
                select.select([conn.fileno()],[],[],.12)
                while conn.pending_events():
                    ev=conn.next_event()
                    if getattr(ev,'damage',None)==ident:
                        frames+=1;conn.damage_subtract(ident);conn.flush()
                now=time.monotonic()
                if now-since>=1:
                    self.fps=round(frames/(now-since));since=now;frames=0
        except (error.XError,AttributeError,OSError):pass
        finally:conn.close()
    def overlay(self,target,data):
        if target!=self.target:
            self.target=target;self.fps=None
            if target:threading.Thread(target=self.count,args=(target,),daemon=True).start()
        if not target or self.locked:
            if self.hud:self.hud.hide()
            return
        if not self.hud:
            self.hud=popup(self.geo)
            self.hud.resize(395,35);self.hud.move(self.geo.x+12,self.geo.y+48)
            def paint(w,c):
                c.set_source_rgba(.06,.02,.14,.9);c.paint()
                c.set_source_rgb(1,.65,.9);c.set_font_size(14)
                cpu,gpu,_=data.get('nums',[None]*3)
                c.move_to(12,23);c.show_text(f"≈ {self.fps or '—'} FPS     CPU {cpu}%    GPU {gpu if gpu!=None else '—'}%    {data.get('temp','—')}°C / {data.get('gpu_temp','—')}°C")
            self.hud.connect('draw',paint)
        self.hud.show();self.hud.queue_draw()
