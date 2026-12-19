"""Render login and Cinnamon crossfade artwork outside the live GTK loop."""
from pathlib import Path
import sys,runpy,cairo,gi
gi.require_version('Gdk','3.0')
import aurora
from PIL import Image

out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
boot=runpy.run_path('boot-art.py')
bg=cairo.ImageSurface.create_from_png('city.png')
city=aurora.Waterfront()
for i,frame in enumerate([9,19,31,43,54,64,74]):
    surface=cairo.ImageSurface(cairo.FORMAT_RGB24,1672,941)
    c=cairo.Context(surface)
    c.set_source_surface(bg);c.paint()
    c.save();c.scale(1672/1200,1)
    t=3.1+i*.47
    city.paint(c,941,t)
    aurora.drive(c,941,t)
    aurora.blossoms(c,941,t)
    c.restore()
    c.set_source_surface(boot['frame'](frame),588,35);c.paint()
    def save(name):
        im=Image.frombytes('RGB',(1672,941),bytes(surface.get_data()),'raw','BGRX')
        im.save(out/name,quality=94,subsampling=0)
    save(f'{i}.jpg')
    if i==5:
        # Reserve contrast for Slick Greeter's left-aligned login controls.
        shade=cairo.LinearGradient(0,0,720,0)
        shade.add_color_stop_rgba(0,.012,.018,.09,.72)
        shade.add_color_stop_rgba(1,.012,.018,.09,0)
        c.set_source(shade);c.paint()
        save('greeter.jpg')
