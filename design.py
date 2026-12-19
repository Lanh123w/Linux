"""Build NOVA theme resources offline, with no renderer process left running."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
from math import pi, sin, exp
import subprocess, sys, wave, struct, tempfile

CSS="""
@import url("file:///usr/share/themes/Mint-Y-Dark-Purple/gtk-3.0/gtk.css");
@define-color theme_selected_bg_color #5642bd;
@define-color theme_selected_fg_color #ffffff;
headerbar, .titlebar, .titlebar.default-decoration {
 background-image:linear-gradient(110deg,#101835,#211747 60%,#102443);
 color:#edf6ff; border-bottom:1px solid #7165bf; box-shadow:inset 0 1px rgba(117,219,255,.34);
}
headerbar .title, .titlebar .title {font-weight:bold;color:#eef7ff;}
.titlebar button.titlebutton, headerbar button.titlebutton {
 background-image:none; background-color:rgba(122,120,222,.17); color:#ccdeff;
 border:1px solid rgba(168,190,255,.24);border-radius:18px;box-shadow:none;
}
.titlebar button.titlebutton:hover {background:#5141af;}
.titlebar button.close:hover {background:#cc3674;}
menu, .context-menu {
 background:rgba(12,16,43,.948); color:#edf2ff; border:1px solid #565798;
 border-radius:12px; padding:5px;
}
menu menuitem {padding:6px 10px; border-radius:7px; color:#e5eeff;}
menu menuitem:disabled {color:#8990ab;}
menu menuitem:hover {background:linear-gradient(100deg,#49319d,#22558a);color:white;}
menu separator {background:#343960;margin:4px 9px;}
.nemo-window, .nemo-window toolbar, .nemo-window .view {background:#0c1127;color:#e6eeff;}
.nemo-window .sidebar, .nemo-window .sidebar .view {background:#131b38;color:#cee1ff;}
.nemo-window .view:selected {background:#513ba7;color:white;}
.nemo-window entry {background:#1a2244;border-radius:10px;color:#eaf3ff;}
"""

# Colored folders use the same folded tab and cut-light motif as the app tiles.
symbols={
'folder':'M14 25h35M14 33h24',
'user-home':'M17 32l15-14 15 14M21 30v15h22V30M29 45V35h6v10',
'folder-download':'M32 17v21m-9-9 9 9 9-9M19 41v5h26v-5',
'folder-documents':'M22 17h14l7 7v23H22zM27 31h11m-11 6h9',
'folder-pictures':'M16 20h32v24H16zM17 40l10-11 9 9 5-5 6 6M39 26h1',
'folder-music':'M26 42V22l17-4v20M26 27l17-4M26 42a5 4 0 1 1-1-3M43 38a5 4 0 1 1-1-3',
'folder-videos':'M23 17l24 15-24 15z',
'folder-desktop':'M16 19h32v21H16zM32 40v6m-8 0h16',
'user-trash':'M19 22h26m-18-5h10M22 27l2 19h16l2-19M29 29v11m6-11v11',
'utilities-terminal':'M18 22l11 10-11 10m15 0h13',
'preferences-system':'M42 32a10 10 0 1 1-20 0 10 10 0 1 1 20 0M32 15v6m0 22v6M15 32h6m22 0h6M20 20l4 4m16 16 4 4M20 44l4-4m16-16 4-4',
'system-file-manager':'M16 41l6-20 18 21 6-20',
'drive-harddisk':'M16 34l5-13h22l5 13v9H16zM17 34h30M40 39h2',
'text-x-generic':'M21 16h14l8 8v24H21zM27 30h10m-10 6h10m-10 6h6'}
aliases={'nemo':'system-file-manager','org.gnome.Nautilus':'system-file-manager',
'gnome-terminal':'utilities-terminal','org.gnome.Terminal':'utilities-terminal',
'cinnamon-settings':'preferences-system','user-desktop':'folder-desktop',
'folder-open':'folder','image-x-generic':'folder-pictures','video-x-generic':'folder-videos',
'audio-x-generic':'folder-music','folder-publicshare':'folder','folder-templates':'folder-documents'}

def icons(base):
    out=base/'scalable'
    out.mkdir(parents=True,exist_ok=True)
    (base/'index.theme').write_text("""[Icon Theme]
Name=NOVA Prism
Inherits=Mint-Y,Adwaita,hicolor
Directories=scalable

[scalable]
Size=48
Type=Scalable
MinSize=12
MaxSize=512
""")
    for i,(name,path) in enumerate(symbols.items()):
        a,b=[('52ddff','365bea'),('b693ff','6735d6'),('50f3ce','0870ad'),('fc86da','8339d0')][i%4]
        tile='<rect x="5" y="5" width="54" height="54" rx="15"/>'
        if name=='folder':
            tile='<path d="M4 19Q4 12 11 12H25L31 18H53Q60 18 60 25V47Q60 54 53 54H11Q4 54 4 47Z"/>'
        (out/(name+'.svg')).write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
<defs><linearGradient id="g" x2=".7" y2="1"><stop stop-color="#{a}"/><stop offset="1" stop-color="#{b}"/></linearGradient></defs>
<g fill="url(#g)" stroke="#d7edff" stroke-opacity=".52">{tile}</g>
<path d="{path}" fill="none" stroke="white" stroke-linejoin="round" stroke-linecap="round" stroke-width="3"/></svg>''')
    for alias,original in aliases.items():
        (out/(alias+'.svg')).write_bytes((out/(original+'.svg')).read_bytes())

def cursors(base):
    out=base/'cursors'
    out.mkdir(parents=True,exist_ok=True)
    (base/'index.theme').write_text('[Icon Theme]\nName=NOVA Neon\nInherits=Bibata-Modern-Classic,Adwaita\n')
    with tempfile.TemporaryDirectory() as temp:
        for names,points,hot in [
            (['left_ptr','default','arrow','top_left_arrow'],[(4,3),(25,16),(16,18),(21,27),(16,29),(11,19),(5,25)],(4,3)),
            (['pointer','hand2','hand1','pointing_hand'],[(12,17),(12,5),(16,4),(17,13),(24,14),(27,18),(25,28),(13,28),(5,17),(8,15)],(13,5)),
            (['text','xterm'],[(10,4),(22,4),(22,7),(18,7),(18,25),(22,25),(22,28),(10,28),(10,25),(14,25),(14,7),(10,7)],(16,16)),
            (['crosshair','cross'],[(14,4),(18,4),(18,14),(28,14),(28,18),(18,18),(18,28),(14,28),(14,18),(4,18),(4,14),(14,14)],(16,16))]:
            tile=Image.new('RGBA',(128,128))
            pts=[(4*x,4*y) for x,y in points]
            draw=ImageDraw.Draw(tile)
            draw.polygon(pts,fill='#7236fd')
            halo=tile.filter(ImageFilter.GaussianBlur(6))
            draw.line(pts+[pts[0]],fill='#091035',width=12,joint='curve')
            draw.line(pts+[pts[0]],fill='#84f7ff',width=5,joint='curve')
            if names[0]=='left_ptr':draw.polygon([(25,26),(75,60),(48,62)],fill='white')
            image=Image.alpha_composite(halo,tile)
            config=Path(temp)/'config'
            lines=[]
            for size in (24,32,40,48,64,96):
                file=Path(temp)/f'{size}.png'
                image.resize((size,size),Image.Resampling.LANCZOS).save(file)
                lines.append(f'{size} {round(hot[0]*size/32)} {round(hot[1]*size/32)} {file.name}\n')
            config.write_text(''.join(lines))
            subprocess.run(['xcursorgen',config.name,str((out/names[0]).resolve())],cwd=temp,check=True)
            for alias in names[1:]:(out/alias).write_bytes((out/names[0]).read_bytes())

def sounds(out):
    out.mkdir(parents=True,exist_ok=True)
    for name,notes,step,tail in [('login',[293.66,440,554.37,659.25,880],.108,1.08),
                                 ('notification',[659.25,987.77],.072,.34),
                                 ('logout',[659.25,554.37,440,293.66],.105,.68)]:
        rate=44100
        with wave.open(str(out/(name+'.wav')),'wb') as f:
            f.setparams((1,2,rate,0,'NONE',''))
            buf=bytearray()
            for i in range(int(rate*((len(notes)-1)*step+tail))):
                sample=0
                for j,freq in enumerate(notes):
                    t=i/rate-j*step
                    if 0<t<tail:
                        a=2*pi*t*freq
                        sample+=(sin(a)+.17*sin(2.004*a)+.06*sin(3*a))*min(t/.012,1)*exp(-5*t/tail)*min(1,(tail-t)/.045)
                buf.extend(struct.pack('<h',round(5200*sample)))
            f.writeframes(buf)

def build(share):
    theme=share/'themes/NOVA-Prism'
    for version in ('gtk-2.0','gtk-3.0','gtk-4.0'):
        folder=theme/version
        folder.mkdir(parents=True,exist_ok=True)
        if version=='gtk-2.0':
            (folder/'gtkrc').write_text('include "/usr/share/themes/Mint-Y-Dark-Purple/gtk-2.0/gtkrc"\n')
        else:
            for suffix in ('','-dark'):
                css=CSS if version=='gtk-3.0' else '@import url("file:///usr/share/themes/Mint-Y-Dark-Purple/gtk-4.0/gtk.css");\nheaderbar {background:linear-gradient(110deg,#101835,#211747,#102443);color:#edf6ff;}'
                (folder/f'gtk{suffix}.css').write_text(css)
    icons(share/'icons/NOVA-Prism')
    cursors(share/'icons/NOVA-Neon')
    sounds(share/'sounds/NOVA-Prism')

if __name__=='__main__':build(Path(sys.argv[1]))
