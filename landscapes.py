"""Single-surface landscapes and lightweight animated overlays for NOVA."""
import random,gi
gi.require_version("Gtk","3.0")
gi.require_version("Gdk","3.0")
from math import sin,cos,pi
from pathlib import Path
import cairo
import aurora
from gi.repository import Gtk,Gdk,GdkPixbuf

names={'city':'Thành phố neon','polar':'Hồ cực quang','sunset':'Hoàng hôn điện tử','orbit':'Vành đai vũ trụ'}
root=Path(__file__).resolve().parent
def color(c,col,a=1):
    c.set_source_rgba(*aurora.rgb(col),a)

def wash(c,y,h,*colors):
    grad=cairo.LinearGradient(0,y,0,y+h)
    for i,col in enumerate(colors):grad.add_color_stop_rgb(i/(len(colors)-1),*aurora.rgb(col))
    c.set_source(grad);c.rectangle(0,y,1200,h);c.fill()

def circle(c,x,y,r):
    c.new_path();c.arc(x,y,r,0,2*pi)

def hills(c,rng,base,amp,col,trees=False):
    y=base
    color(c,col)
    c.move_to(0,675)
    for x in range(0,1205,4):
        y+=rng.uniform(-6,6)+(base-y)*.12
        v=y-amp*(.46+.32*cos(.011*x)+.22*sin(.035*x))*min(1,abs(x-556)/285)
        c.line_to(x,v)
        if trees:
            size=rng.uniform(4,37)*(1+abs(x-556)/410)
            c.line_to(x+2,v-size);c.line_to(x+4,v)
    c.line_to(1200,675);c.close_path();c.fill()

def ribbon(c,t,low):
    # A pair of translucent curtains with a thin luminous lower edge.
    for j,col in enumerate(('56ffd9','778dff')):
        pts=[]
        for x in range(0,1225,24 if low else 12):
            y=233+j*46+46*sin(x*.008+t*.28+j)+22*sin(x*.015-t*.42)+10*cos(x*.038+t*.5)
            pts.append((x,y))
        for dy,a in ((100,.09),(48,.15),(15,.32)):
            c.new_path()
            for x,y in pts:c.line_to(x,y)
            for x,y in reversed(pts):c.line_to(x,y-dy*(1+.29*sin(x*.024+t)))
            color(c,col,a);c.close_path();c.fill()
        color(c,col,.65);c.set_line_width(1.3)
        for x,y in pts:c.line_to(x,y)
        c.stroke()

def ring(c,front):
    c.save();c.translate(546,326);c.rotate(-.27);c.scale(1,.22)
    for r,w,col,a in [(314,59,'9273ea',.34),(321,20,'c090ff',.55),(294,9,'ffe2ef',.85),
                       (342,4,'abbaff',.91),(368,3,'f3b5ff',.69),(280,2,'63e9ff',.82)]:
        color(c,col,a);c.set_line_width(w)
        c.arc(0,0,r,0 if front else pi,pi if front else 2*pi);c.stroke()
    c.restore()

def base(key,width=1280):
    if key=='city':return cairo.ImageSurface.create_from_png(str(root/'city.png'))
    out=cairo.ImageSurface(cairo.FORMAT_RGB24,width,width*9//16)
    c=cairo.Context(out);c.scale(width/1200,out.get_height()/675)
    rng=random.Random(741)
    palettes={'polar':('040f25','143e65','2c9e99','07142e'),
              'sunset':('130c38','701570','ff5e80','180d40'),
              'orbit':('030419','1b1046','332266','070a27')}
    wash(c,0,675,*palettes[key])
    for _ in range(1300 if key=='orbit' else 510):
        x=rng.randrange(1200);y=rng.randrange(675 if key=='orbit' else 350)
        color(c,'e5faff',rng.uniform(.16,.85))
        circle(c,x,y,rng.uniform(.3,1.22));c.fill()
    if key=='polar':
        aurora.glow(c,546,352,297,'4cffe0',.53)
        circle(c,554,314,43);color(c,'eaffff');c.fill()
        for i,col in enumerate(('245584','1a426c','0a2448')):
            hills(c,rng,398+i*17,117-i*8,col)
        wash(c,425,250,'457699','1b395b','07152d')
        for _ in range(1350):
            x=rng.randrange(1200);y=rng.randrange(426,675)
            color(c,'8bf5fa' if abs(x-550)<rng.randrange(25,128) else '65bcef',rng.uniform(.09,.45))
            c.rectangle(x,y,rng.uniform(3,42),.9);c.fill()
        hills(c,rng,712,212,'09152e',True)
        hills(c,rng,771,259,'040b1c',True)
    elif key=='sunset':
        aurora.glow(c,553,328,330,'ff5b51',.77)
        c.save();circle(c,553,333,154);c.clip()
        c.rectangle(390,175,330,120)
        for i in range(12):c.rectangle(390,295+i*16,330,15-i*.96)
        c.clip();wash(c,175,320,'fff5a6','ff9c62','ff298c');c.restore()
        for j,col in enumerate(('8e3277','531963','211046','110b2d')):
            hills(c,rng,425+j*16,148-j*9,col)
        wash(c,460,215,'592260','1e0e3e','09091e')
        color(c,'c16df8',.74);c.set_line_width(1)
        for i in range(-22,23):
            c.move_to(553+i*8,460);c.line_to(553+i*102,675)
        c.stroke()
        color(c,'ff87ce');c.rectangle(0,460,1200,2);c.fill()
    else:
        for _ in range(90):
            x=rng.randrange(1200)
            aurora.glow(c,x,480-x*.28+rng.uniform(-90,90),rng.uniform(15,145),
                        rng.choice(('4e73ff','dd54ff','f490e6')),.16)
        aurora.glow(c,546,326,295,'767bff',.8)
        ring(c,False)
        c.save();circle(c,546,326,160);c.clip()
        grad=cairo.RadialGradient(459,196,4,467,216,249)
        for pos,col in ((0,'ffebcf'),(.26,'ff9edc'),(.53,'8466ea'),(.81,'231651'),(1,'080d26')):
            grad.add_color_stop_rgb(pos,*aurora.rgb(col))
        c.set_source(grad);c.paint()
        c.translate(546,326);c.rotate(-.27)
        for _ in range(95):
            color(c,'ffccec',rng.uniform(.03,.12));c.rectangle(-180,rng.uniform(-160,160),360,rng.uniform(.4,3));c.fill()
        c.restore();ring(c,True)
        hills(c,rng,644,88,'100d32');hills(c,rng,697,121,'07091b')
    return out

def motion(c,h,key,t,low):
    c.save();c.scale(1,h/675)
    if key=='polar':
        ribbon(c,t,low)
        for i in range(28 if low else 66):
            y=427+(i*79.31)%180
            x=540+sin(i*32.4)*(.55*(y-425)+52)+14*sin(t*1.5+i)
            color(c,'baffff',.43+.28*sin(i+t*2));c.rectangle(x,y,9+i%24,1.6);c.fill()
    elif key=='sunset':
        for i in range(14):
            u=((i+t*1.07)%14)/14
            color(c,'fc72ff',.3+.55*u)
            c.rectangle(0,460+215*u**2,1200,.9+u);c.fill()
        for i in range(12):
            x=(t*35+317*i)%1200
            aurora.glow(c,x,460,15,'ff79e4',.66)
    elif key=='orbit':
        for i in range(6 if low else 12):
            a=(t*.21+i*2.4)%(2*pi)
            if a>pi and abs(cos(a))<.54:continue
            r=294+(i%3)*24
            x,y=r*cos(a),.22*r*sin(a)
            x,y=546+x*cos(.27)+y*sin(.27),326+y*cos(.27)-x*sin(.27)
            aurora.glow(c,x,y,10,'86dbff',.9)
            color(c,'ffefff');circle(c,x,y,1.7);c.fill()
    for i in range(16 if low else 36):
        x=(i*331.73+t*(3+i%5))%1200
        y=40+(i*81.62)%308
        aurora.glow(c,x,y,4+i%4,'e4faff',.45+.4*sin(i+t*1.7))
    c.restore()

def thumbnail(key):
    if key=='city':
        return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(root/'city.png'),288,162,False)
    surface=base(key,288)
    c=cairo.Context(surface);c.scale(.24,.24)
    motion(c,675,key,3.5,False)
    return Gdk.pixbuf_get_from_surface(surface,0,0,288,162)

def choose(owner,current):
    dialog=Gtk.Dialog(title='NOVA  •  Hình nền động',transient_for=owner,modal=True)
    dialog.set_name('novaGallery')
    css=Gtk.CssProvider()
    css.load_from_data(b"""
        #novaGallery {background:linear-gradient(120deg,#090e25,#161339);color:#eff4ff;}
        #novaGallery label {color:#eaf2ff;font-weight:bold;}
        #novaGallery #heading {color:#7fe8ff;font-size:15px;letter-spacing:2px;}
        #novaGallery button {border:1px solid #37416b;background:#131a39;
            border-radius:14px;padding:7px;box-shadow:none;}
        #novaGallery button:hover {border-color:#87ecff;background:#222d55;}
        #novaGallery button.suggested-action {background:linear-gradient(110deg,#173862,#39246a);
            border-color:#9793ff;box-shadow:inset 0 0 12px rgba(89,166,255,.22);}
    """)
    Gtk.StyleContext.add_provider_for_screen(dialog.get_screen(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    heading=Gtk.Label(label='NOVA    /    HÌNH NỀN ĐỘNG',xalign=0,margin_start=20,margin_top=16)
    heading.set_name('heading')
    dialog.get_content_area().add(heading)
    dialog.set_position(Gtk.WindowPosition.MOUSE)
    dialog.set_resizable(False)
    grid=Gtk.Grid(row_spacing=12,column_spacing=12,margin=16)
    dialog.get_content_area().add(grid)
    for i,(key,label) in enumerate(names.items()):
        btn=Gtk.Button()
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=7,margin=5)
        box.add(Gtk.Image.new_from_pixbuf(thumbnail(key)))
        box.add(Gtk.Label(label=('✓   ' if current==key else '')+label))
        btn.add(box)
        if current==key:btn.get_style_context().add_class('suggested-action')
        btn.connect('clicked',lambda _,index=i:dialog.response(index+1))
        grid.attach(btn,i%2,i//2,1,1)
    dialog.add_button('Đóng',Gtk.ResponseType.CANCEL)
    dialog.show_all()
    try:
        response=dialog.run()
        return list(names)[response-1] if 1<=response<=len(names) else None
    finally:
        Gtk.StyleContext.remove_provider_for_screen(dialog.get_screen(),css)
        dialog.destroy()
