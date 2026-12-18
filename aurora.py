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

def glass(bg):
    # Blur only a reduced copy. Avoid decoding the full PNG again in Pillow.
    surface=cairo.ImageSurface(cairo.FORMAT_RGB24,400,225)
    ctx=cairo.Context(surface)
    ctx.scale(400/bg.get_width(),225/bg.get_height())
    ctx.set_source_surface(bg)
    ctx.get_source().set_filter(cairo.FILTER_BEST)
    ctx.paint()
    small=Image.frombytes('RGB',(400,225),bytes(surface.get_data()),'raw','BGRX')
    surface.get_data()[:]=small.filter(ImageFilter.GaussianBlur(5)).tobytes('raw','BGRX')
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

def panel_logo(c,t,light=False,hover=False,accent='bd59ff'):
    """Orbital monogram and a hand-lettered wordmark in 125 x 35 panel units."""
    c.save()
    c.rectangle(1,0,124,35);c.clip()
    phase=2*pi*(t%4)/4
    ice='0069cc' if light else '40eaff'
    purple='7519ce' if light else accent
    ink='111c4c' if light else 'eefaff'
    def gradient(x,y,u,v,*colors):
        g=cairo.LinearGradient(x,y,u,v)
        for i,col in enumerate(colors):g.add_color_stop_rgb(i/(len(colors)-1),*rgb(col))
        return g
    c.translate(24,17.5)
    glow(c,0,0,20,purple,.56 if hover else .32)
    c.save();c.rotate(-.55+.15*sin(phase))
    c.scale(1,.67+.09*cos(phase))
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i,col in enumerate((ice,purple)):
        a=phase+i*pi
        c.set_source_rgba(*rgb(col),.42);c.set_line_width(.85)
        c.arc(0,0,15,a-pi+.12,a);c.stroke()
        for j in range(14):
            b=a-j*.112
            c.set_source_rgba(*rgb(col),1-j/15)
            c.set_line_width(1.65-.07*j)
            c.arc(0,0,15,b-.115,b);c.stroke()
        x,y=15*cos(a),15*sin(a)
        glow(c,x,y,6,col,.95)
        c.set_source_rgb(*rgb(ink));c.arc(x,y,1.36,0,2*pi);c.fill()
    c.restore()
    c.scale(1+.048*sin(2*phase)+.09*hover,1+.09*hover)
    c.move_to(-8,6.6);c.line_to(-5.3,-6.6);c.line_to(2.5,2)
    c.line_to(4.4,-6.6);c.line_to(8,-6.6);c.line_to(5.1,6.6)
    c.line_to(2.6,6.6);c.line_to(-3.3,0);c.line_to(-4.7,6.6);c.close_path()
    c.set_source(gradient(-6,-6,6,5,ice,ink,purple));c.fill()
    c.restore()
    c.save();c.translate(47,12.5);c.transform(cairo.Matrix(1,0,-.17,1,0,0))
    c.set_line_width(2.25);c.set_line_join(cairo.LINE_JOIN_ROUND)
    def oval(x):
        c.new_sub_path()
        for i,(u,v) in enumerate([(x+7.7,2.3),(x+7.7,7.7),(x+2.3,7.7),(x+2.3,2.3)]):
            c.arc(u,v,2.3,(i-1)*pi/2,i*pi/2)
        c.close_path()
    c.move_to(0,10.8);c.line_to(0,0);c.line_to(10,10);c.line_to(10,-.8)
    oval(14)
    c.move_to(27,-.3);c.line_to(32.5,10);c.line_to(38,-.3)
    c.move_to(38,10.4);c.line_to(44,0);c.line_to(50,10.4)
    c.move_to(42,7);c.line_to(48,7)
    c.set_source(gradient(0,0,0,11,ink,ink,'304a88' if light else 'a7bdfa'));c.stroke()
    oval(56)
    c.move_to(80,0);c.line_to(72.5,0);c.curve_to(69,0,69,5,72.5,5)
    c.line_to(77.5,5);c.curve_to(81,5,81,10,77.5,10);c.line_to(69.8,10)
    c.set_source(gradient(56,0,80,10,ice,purple,'aa14b9' if light else 'ff76ef'));c.stroke()
    c.restore()
    # A narrow specular highlight crosses the lettering once per orbit.
    pos=(t%4)/4
    if .18<pos<.73:
        x=42+(pos-.18)*163
        glow(c,x,17,9,ice,.34*sin((pos-.18)*pi/.55))
        y=12.5+10*((x-42)/90)
        glow(c,x,y,3,ink,.68)

# Coordinates in the original 1672 × 941 city artwork.
def _rim(c,x,y,rx,ry,angle,mirror=False):
    c.save()
    c.translate(x,y)
    c.scale(rx,ry)
    c.arc(0,0,1,0,2*pi);c.clip()
    # Fixed brake rotor and caliper behind the rotating alloy.
    c.set_source_rgb(.018,.012,.063);c.paint()
    c.set_source_rgb(.084,.056,.16);c.arc(0,0,.71,0,2*pi);c.fill()
    c.set_source_rgb(.025,.03,.08);c.arc(0,0,.61,0,2*pi);c.fill()
    c.set_source_rgb(.72,.07,.29);c.set_line_width(.14)
    c.arc(0,0,.62,2.68,3.45);c.stroke()
    # An asymmetric hub offset shows the depth of the concave spokes.
    for k in range(7):
        a=angle+k*2*pi/7
        u,v=cos(a),sin(a)
        for side in (-1,1):
            tip=a+side*.155
            tx,ty=cos(tip),sin(tip)
            c.move_to(.22+.14*u,.14*v)
            c.line_to(.11+.58*u,.58*v)
            c.line_to(tx,ty)
            c.line_to(tx-.056*ty,ty+.056*tx)
            c.line_to(.08+.55*u-.06*v,.55*v+.06*u)
            c.line_to(.22+.14*u-.115*v,.14*v+.115*u)
            c.close_path()
            shine=.5+.5*cos(tip+1.95)
            c.set_source_rgb(.12+.26*shine,.07+.22*shine,.32+.53*shine);c.fill()
    c.set_source_rgb(.04,.018,.09);c.arc(.22,0,.205,0,2*pi);c.fill()
    c.set_source_rgb(.64,.61,1);c.arc(.22,0,.065,0,2*pi);c.fill()
    for a,col in ((angle,'71dcff'),(angle+pi,'ef42ff')):
        c.set_source_rgba(*rgb(col),.92 if not mirror else .4)
        c.set_line_width(.047);c.arc(0,0,.966,a,a+.95);c.stroke()
    c.restore()

def drive(c,h,t,low=False):
    c.save()
    c.scale(1200/1672,h/941)
    c.rectangle(760,654,546,191);c.clip()
    # Camera tracks a car moving left. Road speed follows angular velocity.
    distance=158*t+18*sin(1.4*t)
    angle=-distance/41
    for x,y,rx,ry,contact in ((867.5,749,10.4,25.4,781),(1022.5,757,18.1,34.7,800)):
        _rim(c,x,y,rx,ry,angle)
        if not low:
            c.save()
            c.translate(0,contact+2)
            c.scale(1,-.72)
            c.translate(0,-contact)
            c.rectangle(x-rx-1,y-ry-1,2*rx+2,2*ry+2);c.clip()
            c.push_group()
            _rim(c,x,y,rx,ry,angle,True)
            c.pop_group_to_source();c.paint_with_alpha(.33);c.restore()
        # Droplets leave the tyre tangentially, then fall back toward the road.
        for k in range(6 if low else 22):
            age=(distance/67+k*.618034)%1
            px=x+5+age*(45+9*(k%6))
            py=contact+age*4-(7+5*(k%5))*4*age*(1-age)
            c.set_source_rgba(.52,.67,1,.62*(1-age)**2)
            c.set_line_width(.65+.34*(k%3));c.move_to(px,py)
            c.rel_line_to(1+age*4,(age-.5)*3);c.stroke()
    for k in range(8 if low else 23):
        depth=(k*.382)%1
        px=760+(k*179.3+distance*(.95+.55*depth))%546
        py=806+depth*34+(px-1000)*.019
        size=14+34*depth
        c.set_source_rgba(*rgb(('62ceff','e155ff','8679ff')[k%3]),.28*sin(pi*(px-760)/546))
        c.set_line_width(.6+depth);c.move_to(px,py);c.rel_line_to(size,size*.032);c.stroke()
    # Passing lights move across real body contours, leaving the silhouette intact.
    c.save()
    c.move_to(890,732);c.line_to(1010,693);c.line_to(1100,690)
    c.line_to(984,715);c.line_to(965,753);c.line_to(908,757);c.close_path();c.clip()
    p=850+distance%340
    g=cairo.LinearGradient(p,680,p+43,694)
    for pos,alpha in [(0,0),(.58,.17),(.64,.39),(.69,.14),(1,0)]:
        g.add_color_stop_rgba(pos,.24,.76,1,alpha)
    c.set_source(g);c.paint();c.restore()
    for x in (1107,1153,1267):
        glow(c,x,711,21,'ff1bef',.29+.14*sin(t*3+x))
    c.restore()
