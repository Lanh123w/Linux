"""Render NOVA's Plymouth two-step spinner without modifying the Mint theme."""
import cairo,math,sys
from pathlib import Path
dest=Path(sys.argv[1])
dest.mkdir(parents=True,exist_ok=True)
pi=math.pi
for i in range(30):
    s=cairo.ImageSurface(cairo.FORMAT_ARGB32,440,246)
    c=cairo.Context(s)
    def color(a):
        g=cairo.LinearGradient(160,0,280,0)
        g.add_color_stop_rgba(0,.17,.87,1,a);g.add_color_stop_rgba(1,.7,.32,1,a)
        c.set_source(g)
    c.set_line_cap(cairo.LINE_CAP_ROUND);c.set_line_join(cairo.LINE_JOIN_ROUND)
    phase=i*2*pi/30
    for width,alpha in [(24,.025),(14,.06),(7,.15),(2.5,1)]:
        c.set_line_width(width)
        color(.22*alpha);c.arc(220,91,57,0,2*pi);c.stroke()
        color(alpha)
        for start in [phase,phase+pi]:
            c.arc(220,91,57,start,start+1.94);c.stroke()
    for width,a in [(20,.04),(12,.13),(7,1)]:
        color(a);c.set_line_width(width);c.move_to(193,113);c.line_to(202,69);c.line_to(236,113);c.line_to(246,69);c.stroke()
    c.select_font_face('DejaVu Sans',1,1);c.set_font_size(34)
    text='NOVA OS'
    c.move_to(220-c.text_extents(text).x_advance/2,202)
    c.set_source_rgb(.94,.97,1);c.show_text('NOVA ');c.set_source_rgb(.68,.39,1);c.show_text('OS')
    s.write_to_png(str(dest/f'throbber-{i+1:04}.png'))
cairo.ImageSurface(cairo.FORMAT_ARGB32,4,4).write_to_png(str(dest/'watermark.png'))
