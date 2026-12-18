"""Cairo effects. All positions use a 1200-unit wide canvas."""
import cairo, time, math
from math import sin, cos, pi
from gi.repository import Gdk,GdkPixbuf
from PIL import Image,ImageFilter

def rgb(s):
    return tuple(int(s[i:i+2],16)/255 for i in (0,2,4))

def glow(c,x,y,r,col,alpha):
    p=cairo.RadialGradient(x,y,0,x,y,r)
    p.add_color_stop_rgba(0,*rgb(col),alpha)
    p.add_color_stop_rgba(1,*rgb(col),0)
    c.set_source(p);c.rectangle(x-r,y-r,r*2,r*2);c.fill()

def glass(path):
    with Image.open(path) as im:
        small=im.convert('RGB').resize((400,225)).filter(ImageFilter.GaussianBlur(5))
        surface=cairo.ImageSurface(cairo.FORMAT_RGB24,400,225)
        surface.get_data()[:]=small.tobytes('raw','BGRX')
        surface.mark_dirty()
        return surface

def tint(cover):
    if cover is None:return '343979'
    pixels=cover.scale_simple(5,5,GdkPixbuf.InterpType.BILINEAR)
    data=pixels.get_pixels()
    def sample(i,j):
        n=i*pixels.get_rowstride()+j*pixels.get_n_channels()
        return data[n:n+3]
    best=max((sample(i,j) for i in range(5) for j in range(5)),
             key=lambda a:max(a)-min(a)+sum(a)*.08)
    return ''.join('%02x'%int(v*.37+12) for v in best)

def sky(c,h,t,hour,mouse,low):
    dx,dy=mouse
    daylight=max(0,sin((hour-5.5)*pi/13))
    dusk=max(0,1-abs(hour-17.5)/2.5)
    grad=cairo.LinearGradient(0,0,0,h)
    grad.add_color_stop_rgba(0,.19,.62,1,.28*daylight)
    grad.add_color_stop_rgba(.56,1,.38,.27,.22*dusk+.06*daylight)
    grad.add_color_stop_rgba(1,.04,.02,.22,.15)
    c.set_source(grad);c.paint()
    c.save();c.translate(dx*10,dy*4)
    for i in range(2 if low else 5):
        c.save();c.translate(130+(t*4+216*i)%1100,h*(.34+.04*sin(i*7)));c.scale(1,.22)
        glow(c,0,0,220,'94baff' if i%2 else 'be8cff',.12);c.restore()
    c.restore()
    for i in range(12 if low else 48):
        p=(i*89.317+t*(100+29*(i%7)))%(h+44)
        x=(i*511.19+dx*16-p*.19)%1200
        c.set_source_rgba(.43,.78,1,.12+.05*(i%3));c.set_line_width(.5+i%3*.22)
        c.move_to(x,p);c.rel_line_to(2+i%3,-11-5*(i%3));c.stroke()
    for i in range(10 if low else 48):
        y=h*(.77+.15*((i*.618)%1))
        x=210+(i*167.1)%960+5*sin(t*2+i)
        c.set_source_rgba(*rgb(('47deff','cb63ff','ff9fef')[i%3]),.12+.10*sin(t*3+i))
        c.set_line_width(1);c.move_to(x,y);c.rel_line_to(12+9*sin(t+i),0);c.stroke()
    p=t%9
    if p<1.6:
        x=705-p*257;y=120+p*87
        g=cairo.LinearGradient(x,y,x+120,y-40)
        g.add_color_stop_rgba(0,.85,1,1,.92);g.add_color_stop_rgba(1,.24,.55,1,0)
        c.set_source(g);c.set_line_width(1.4);c.move_to(x,y);c.rel_line_to(120,-40);c.stroke()
        glow(c,x,y,9,'8bdcff',.8)

class Core:
    def __init__(self):
        self.phase=[0,pi]
        self.last=0
    def paint(self,c,x,y,t,d,boost,mouse):
        elapsed=min(.2,max(0,t-self.last));self.last=t
        temps=[int(v) for v in (d.get('temp'),d.get('gpu_temp')) if str(v).isdigit()]
        heat=max(temps or [0])
        colors=('ff2359','be46ff') if boost else ('ff694a','ff2381') if heat>=82 else ('ffb450','ea54ff') if heat>=68 else ('45eaff','ac62ff')
        c.save();c.translate(x,y);c.set_line_cap(cairo.LINE_CAP_ROUND)
        glow(c,0,0,94,'09052a',.95)
        glow(c,0,0,78,colors[0],.22)
        c.set_source_rgba(.02,.03,.15,.76);c.arc(0,0,46,0,2*pi);c.fill()
        for i,col in enumerate(colors):
            load=d.get('nums',[0,0])[i] or 0
            self.phase[i]+=elapsed*(.48+load*.037)*(1 if not i else -1)
            a=self.phase[i]
            c.save();c.rotate((1 if i else -1)*(.56+.14*sin(t*.5))+mouse[0]*.13)
            c.scale(1,.58+.05*cos(t*.7+i)+mouse[1]*.06)
            r=68+i*5
            for j in range(48):
                b=a+j*pi/24
                c.set_source_rgba(*rgb(col),.44+.48*(j%12==0));c.set_line_width(1)
                c.arc(0,0,r+4,b,b+.045);c.stroke()
            for width,alpha in [(12,.12),(6,.26),(2.25,1)]:
                c.set_line_width(width);c.set_source_rgba(*rgb(col),alpha)
                c.arc(0,0,r,a-1.3-load*.013,a);c.stroke()
            glow(c,r*cos(a),r*sin(a),12,col,1);glow(c,r*cos(a),r*sin(a),4,'ffffff',1)
            c.restore()
        c.translate(4*mouse[0],4*mouse[1]+2*sin(t*1.8))
        c.scale(.86+.13*cos(t*.85),1)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        for z in range(6,-1,-1):
            c.move_to(-19,16+z);c.line_to(-12,-17+z);c.line_to(12,16+z);c.line_to(19,-17+z)
            g=cairo.LinearGradient(-18,0,18,0)
            for pos,col in enumerate(colors):
                g.add_color_stop_rgb(pos,*(v*(.38 if z else 1) for v in rgb(col)))
            c.set_source(g);c.set_line_width(5);c.stroke()
        c.restore()

def turbine(c,x,y,rpm,col,t):
    c.save();c.translate(x,y)
    c.set_source_rgba(*rgb(col),.9)
    c.arc(0,0,7,0,pi*2);c.set_line_width(.8);c.stroke()
    c.rotate(t*min(8,rpm/800))
    for j in range(6):
        c.rotate(pi/3);c.move_to(0,0);c.curve_to(2,-2,4,-3,6,0);c.line_to(5,2);c.close_path();c.fill()
    c.restore()
