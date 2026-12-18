"""Generate the transparent Plymouth sequence and an optional animated preview."""
import argparse
from pathlib import Path
from math import pi, sin, cos, hypot
import cairo

COUNT = 90
W, H = 496, 304
CYAN = (.12,.88,1)
BLUE = (.34,.46,1)
VIOLET = (.72,.24,1)
WHITE = (.91,.98,1)

def ramp(t,a,b):
    x=max(0,min(1,(t-a)/(b-a)))
    return x*x*(3-2*x)

def frame(i):
    surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H)
    c=cairo.Context(surface)
    c.translate(W/2,121)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    t=i/COUNT
    fade=1-ramp(t,.88,1)
    def glow(x,y,r,rgb,alpha):
        g=cairo.RadialGradient(x,y,0,x,y,r)
        for k,v in [(0,1),(.16,.55),(.44,.13),(1,0)]:
            g.add_color_stop_rgba(k,*rgb,v*alpha)
        c.set_source(g);c.rectangle(x-r,y-r,2*r,2*r);c.fill()
    def ray(x,y,r,alpha):
        glow(x,y,r*.4,CYAN,.47*alpha)
        for length,h in [(r,.85),(r*.32,1.7)]:
            g=cairo.LinearGradient(x-length,y,x+length,y)
            for f,a in [(0,0),(.5,alpha),(1,0)]:g.add_color_stop_rgba(f,*WHITE,a)
            c.set_source(g);c.rectangle(x-length,y-h/2,length*2,h);c.fill()
        glow(x,y,7,WHITE,alpha)
    def paint_path(p,alpha,core):
        path=c.copy_path();c.new_path()
        for w,k in [(core+24,.035),(core+13,.075),(core+6,.16),(core+2,.23),(core,1)]:
            c.append_path(path);c.set_source(p);c.set_line_width(w)
            c.push_group();c.stroke();c.pop_group_to_source();c.paint_with_alpha(k*alpha)
    def gradient():
        g=cairo.LinearGradient(-63,-18,63,18)
        for pos,rgb in [(0,CYAN),(.55,BLUE),(1,VIOLET)]:g.add_color_stop_rgb(pos,*rgb)
        return g
    # Two counterbalanced light trails orbit a slowly settling lens.
    show=ramp(t,0,.065)*fade
    glow(-35,-7,114,BLUE,.22*show);glow(39,16,92,VIOLET,.16*show)
    # Three tilted orbital planes with a shared luminous horizon.
    for layer in range(3):
        c.save()
        c.rotate((layer-1)*.54+.16*sin(t*2*pi))
        c.scale(1,.32+layer*.085)
        r=110+layer*11
        a=t*2*pi*(1 if layer%2 else -1)+layer*2.09
        col=(CYAN,BLUE,VIOLET)[layer]
        c.arc(0,0,r,0,2*pi);c.set_line_width(1.15)
        c.set_source_rgba(*col,.28*show);c.stroke()
        for j in range(26):
            b=a-j*.055
            c.arc(0,0,r,b-.055,b)
            c.set_line_width(2.3);c.set_source_rgba(*col,show*(1-j/26)**2);c.stroke()
        glow(r*cos(a),r*sin(a),14,col,show)
        glow(r*cos(a),r*sin(a),5,WHITE,show)
        c.restore()
    for j in range(64):
        a=j*2.39996
        r=48+(j*53%102)+24*t
        glow(r*cos(a)*1.38,r*sin(a)*.62,1+j%3,CYAN if j%3 else VIOLET,
             show*(.4+.35*sin(2*pi*t+j)))
    radius=72+12*(1-ramp(t,0,.35))
    c.arc(0,0,radius,0,2*pi);c.set_source_rgba(.33,.52,.95,.23*show);c.set_line_width(1.25);c.stroke()
    phase=pi*(3.35*t+.84*ramp(t,0,.35)-.58)
    for j,rgb in enumerate([CYAN,VIOLET]):
        a=phase+j*pi
        span=.12+2.32*ramp(t,0,.24)-.56*ramp(t,.35,.67)
        c.arc(0,0,radius,a-span,a)
        g=cairo.LinearGradient(radius*cos(a-span),radius*sin(a-span),radius*cos(a),radius*sin(a))
        g.add_color_stop_rgba(0,*rgb,.04);g.add_color_stop_rgb(.78,*rgb);g.add_color_stop_rgb(1,*WHITE)
        paint_path(g,show,3.2)
        glow(radius*cos(a),radius*sin(a),18,rgb,show*.9)
        glow(radius*cos(a),radius*sin(a),5,WHITE,show)
    # Trace the N by distance along the three original strokes.
    pts=[(-35,29),(-23,-29),(21,29),(35,-29)]
    lengths=[hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(pts,pts[1:])]
    remaining=sum(lengths)*ramp(t,.065,.51)
    if remaining>0:
        c.move_to(*pts[0])
        for a,b,length in zip(pts,pts[1:],lengths):
            f=min(1,remaining/length)
            x,y=(a[k]+f*(b[k]-a[k]) for k in (0,1))
            c.line_to(x,y);remaining-=length
            if remaining<=0:break
        paint_path(gradient(),fade,8)
        ray(x,y,44,(1-ramp(t,.49,.59))*ramp(t,.065,.11))
    flash=ramp(t,.44,.52)*(1-ramp(t,.52,.70))
    ray(0,0,236,.72*flash)
    for k in range(18):
        a=k*2.39996;rr=78+(15+4*(k%7))*ramp(t,.46,.88)
        glow(rr*cos(a),rr*sin(a),2+k%3,CYAN if k%2 else VIOLET,.7*flash)
    # Draw the wordmark as paths so no font is needed during boot.
    c.select_font_face('DejaVu Sans',cairo.FONT_SLANT_OBLIQUE,cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(38)
    letters='NOVA OS';adv=[c.text_extents(ch).x_advance for ch in letters]
    x=-(sum(adv)+6*4)/2
    for k,ch in enumerate(letters):
        alpha=ramp(t,.405+k*.023,.55+k*.023)*fade
        c.move_to(x,145+8*(1-alpha));c.text_path(ch)
        c.set_source_rgba(*(WHITE if k<5 else VIOLET),alpha);c.fill()
        x+=adv[k]+4
    return surface

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('--preview',action='store_true')
    args=ap.parse_args();args.folder.mkdir(parents=True,exist_ok=True)
    preview=[]
    for i in range(COUNT):
        surf=frame(i)
        surf.write_to_png(str(args.folder/f'throbber-{i+1:04}.png'))
        if args.preview:
            from PIL import Image
            bg=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H)
            ctx=cairo.Context(bg)
            g=cairo.LinearGradient(0,0,0,H);g.add_color_stop_rgb(0,.012,.02,.102);g.add_color_stop_rgb(1,.067,.047,.188)
            ctx.set_source(g);ctx.paint();ctx.set_source_surface(surf);ctx.paint()
            if i==64:bg.write_to_png('boot-preview.png')
            preview.append(Image.frombytes('RGB',(W,H),bytes(bg.get_data()),'raw','BGRX'))
    if preview:
        preview[0].save('boot-preview.webp',save_all=True,append_images=preview[1:],duration=40,loop=0,quality=91,method=4)
    cairo.ImageSurface(cairo.FORMAT_ARGB32,4,4).write_to_png(str(args.folder/'watermark.png'))
if __name__=='__main__':main()
