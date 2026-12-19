"""Validate generated resources without changing system preferences."""
import tempfile,wave,gi
from pathlib import Path
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,GdkPixbuf
import design

with tempfile.TemporaryDirectory() as directory:
    share=Path(directory)
    design.build(share)
    provider=Gtk.CssProvider()
    provider.load_from_path(str(share/'themes/NOVA-Prism/gtk-3.0/gtk.css'))
    theme=Gtk.IconTheme.new()
    theme.prepend_search_path(str(share/'icons'))
    theme.set_custom_theme('NOVA-Prism')
    for name in [*design.symbols,*design.aliases]:
        info=theme.lookup_icon(name,32,0)
        assert info and 'NOVA-Prism' in info.get_filename(),name
        assert info.load_icon().get_width()==32
    assert theme.lookup_icon('dialog-warning',24,0)
    for name in ('left_ptr','default','hand2','pointer','text','crosshair'):
        assert (share/'icons/NOVA-Neon/cursors'/name).read_bytes()[:4]==b'Xcur'
    for name in ('login','notification','logout'):
        with wave.open(str(share/'sounds/NOVA-Prism'/(name+'.wav'))) as f:
            assert f.getframerate()==44100 and f.getnframes()>10000
            assert any(f.readframes(f.getnframes()))
    print('PASS GTK, icons, fallback, cursor files and three PCM sounds')
