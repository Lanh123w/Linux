"""Small crossfade sequence for Cinnamon's own password-protected screensaver."""
from PIL import Image, ImageEnhance,ImageFilter
from pathlib import Path
import sys,runpy,io
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
boot=runpy.run_path('boot-art.py')
bg=Image.open('city.png').convert('RGB').resize((1680,945)).filter(ImageFilter.GaussianBlur(2))
for i,frame in enumerate([9,19,31,43,54,64,74]):
    x=8+i*10
    scene=ImageEnhance.Color(bg.crop((x,18,1600+x,918))).enhance(1.25)
    buf=io.BytesIO();boot['frame'](frame).write_to_png(buf)
    logo=Image.open(buf).convert('RGBA').crop((0,0,496,225))
    scene.paste(logo,(552,40),logo)
    scene.save(out/f'{i}.jpg',quality=91)
