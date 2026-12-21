"""Single-surface landscapes and lightweight animated overlays for NOVA."""
import gi
gi.require_version("Gtk","3.0")
gi.require_version("Gdk","3.0")
from math import sin,cos,pi
from pathlib import Path
import cairo
import aurora
from gi.repository import Gtk,Gdk,GdkPixbuf

names={'polar':'Hồ cực quang','sunset':'Chiều hoa anh đào','orbit':'Vành đai vũ trụ','city':'Thành phố neon'}
root=Path(__file__).resolve().parent

def source(key):
    return root/'city.png' if key=='city' else root/'wallpapers'/(key+'.jpg')

def base(key,width=None):
    if key=='city':return cairo.ImageSurface.create_from_png(str(source(key)))
    if width is None:
        display=Gdk.Display.get_default()
        width=max((display.get_monitor(i).get_geometry().width for i in range(display.get_n_monitors())),default=1920) if display else 1920
    width=min(3840,width)
    height=round(width*9/16)
    pixels=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(source(key)),width,height,False)
    out=cairo.ImageSurface(cairo.FORMAT_RGB24,width,height)
    c=cairo.Context(out)
    Gdk.cairo_set_source_pixbuf(c,pixels,0,0);c.paint()
    return out

_halo=cairo.ImageSurface(cairo.FORMAT_A8,64,64)
aurora.glow(cairo.Context(_halo),32,32,32,'ffffff',1)

def mist(c,x,y,w,h,col,a):
    c.save();c.translate(x-w,y-h);c.scale(w/32,h/32)
    c.set_source_rgba(*aurora.rgb(col),a)
    c.mask_surface(_halo,0,0)
    c.restore()

def polar(c,t,low):
    # Sweep narrow luminous curtains along the photographed ridgeline.
    for i in range(26 if low else 50):
        u=(i*.618034+t*.036)%1
        x=538+u*630
        y=370-.42*(x-538)+45*sin(6*u+t*.6)
        length=90+46*sin(17*u+t*1.1)
        c.save();c.translate(x,y);c.rotate(.23)
        mist(c,0,0,18,length,'49ffcd',.22*sin(pi*u)**2)
        c.restore()
    for i in range(45 if low else 106):
        phase=i*2.39
        y=592+(i*43.37+t*12)%205
        x=819+250*sin(phase)+24*sin(phase+t*.85)
        alpha=(.5+.5*sin(t*2.3+phase))*.65*sin(pi*(y-592)/205)
        mist(c,x,y,12+(y-592)*.19,2.1,'7fffea',alpha)
    aurora.glow(c,324,552,57,'ffac48',.24+.09*sin(3*t))
    for i in range(28 if low else 65):
        z=.4+.6*((i*.382)%1)
        x=(i*541.37-t*24*z+19*sin(t+i))%1672
        y=(i*132.73+t*59*z)%941
        c.set_source_rgba(.86,.97,1,z*.8)
        c.arc(x,y,2.25*z,0,2*pi);c.fill()

def sunset(c,t,low):
    for i in range(5):
        mist(c,408+238*sin(.16*t+i),599+i*38,218,34,'ffd0f2',.14)
    for i,(x,y) in enumerate(((1016,286),(985,395),(958,503),(1195,592),(1358,267),(1580,602))):
        aurora.glow(c,x,y,44,'ffb338',.35+.18*sin(4*t+i)+.06*cos(t*7))
    aurora.glow(c,550,476,152,'ffab56',.19+.09*sin(t*.7))
    for i in range(24 if low else 52):
        z=(i*.38197)%1
        age=(t/(7+z*6)+i*.618)%1
        phase=i*2.399+t*(1.3+z)
        x=(i*181.3)%815+age*720+48*sin(phase)
        y=age*962+13*cos(phase*1.75)
        size=3+7*z*z
        alpha=min(1,age*8,(1-age)*8)
        c.save();c.translate(x,y);c.rotate(phase+.55*sin(phase))
        c.scale(size,size*(.17+.56*abs(cos(phase*1.3))))
        c.move_to(-1,0);c.curve_to(-.1,-1.28,1,-.9,1,-.16)
        c.line_to(.67,0);c.curve_to(1.5,.81,-.05,1,-1,0)
        c.set_source_rgba(1,.52+.3*z,.72+.2*z,.96*alpha);c.fill()
        c.set_source_rgba(1,.97,.88,.75*alpha)
        c.set_line_width(.13);c.move_to(-.8,0);c.line_to(.65,0);c.stroke()
        c.restore()

def orbit(c,t,low):
    # Orbit debris along the visible near rim in perspective.
    for i in range(17 if low else 38):
        u=(i*.618+t*(.043+.005*(i%3)))%1
        x=38+1540*u
        y=641-455*u-93*u*u+17*sin(i*8.4)
        aurora.glow(c,x,y,3+i%5,'e0caff',.90*sin(pi*u))
    for i in range(4):
        age=(t/6.2+.27*i)%1
        x=1570-age*530
        y=53+96*i+age*174
        g=cairo.LinearGradient(x,y,x+93,y-31)
        g.add_color_stop_rgba(0,.7,.95,1,.9*sin(pi*age))
        g.add_color_stop_rgba(1,.65,.45,1,0)
        c.set_source(g);c.set_line_width(1.8);c.move_to(x,y);c.rel_line_to(93,-31);c.stroke()
        aurora.glow(c,x,y,10,'acfaff',sin(pi*age))
    for i,(x,y) in enumerate(((480,850),(1494,713),(372,799),(1368,726))):
        aurora.glow(c,x,y,63,'34caff',.26+.21*sin(t*2+i))
    for i in range(27 if low else 60):
        x=1110+(i*151.32)%550
        y=(i*289.31)%550
        aurora.glow(c,x,y,3+i%6,'ffcfff',.5+.49*sin(t*2+i))

def motion(c,h,key,t,low):
    c.save();c.scale(1200/1672,h/941)
    {'polar':polar,'sunset':sunset,'orbit':orbit}[key](c,t,low)
    c.restore()

def thumbnail(key):
    return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(source(key)),288,162,False)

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
        box.add(Gtk.Label(label=('✓   ' if current==key else '')+label+('   ·   4K' if key!='city' else '')))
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
