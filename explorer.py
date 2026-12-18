"""Local file browser with thumbnail and media preview."""
import gi,os,subprocess
from pathlib import Path
gi.require_version('Gtk','3.0')
from gi.repository import Gtk, Gio, GLib, GdkPixbuf, Gdk
class Explorer(Gtk.Window):
    def __init__(self,folder=None):
        super().__init__(title='NOVA  •  Tệp')
        self.set_default_size(960,600)
        self.set_position(Gtk.WindowPosition.MOUSE)
        self.set_name('novaFiles')
        css=Gtk.CssProvider()
        css.load_from_data(b"""
        #novaFiles, #novaFiles box, #novaFiles viewport, #novaFiles scrolledwindow, #novaFiles list {background:#090e25;color:#e9efff;}
        #novaFiles button, #novaFiles entry {border:1px solid #384978; background:#182247; color:#dceaff; border-radius:10px; padding:8px;}
        #novaFiles button:hover, #novaFiles row:selected, #novaFiles flowboxchild:selected {background:#45348b;}
        #novaFiles label {color:#e9efff;} #novaFiles row, #novaFiles flowboxchild {border-radius:9px;padding:5px;}
        """)
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        layout=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12)
        layout.set_border_width(15);self.add(layout)
        bar=Gtk.Box(spacing=8);layout.pack_start(bar,False,False,0)
        def button(container,label,fn):
            b=Gtk.Button(label=label);b.connect('clicked',lambda *_:fn());container.pack_start(b,False,False,0)
        button(bar,'↑',lambda:self.goto(self.folder.parent))
        self.path=Gtk.Entry();self.path.connect('activate',lambda e:self.goto(Path(e.get_text()).expanduser()))
        bar.pack_start(self.path,True,True,0)
        self.search=Gtk.SearchEntry();self.search.set_placeholder_text('Tìm trong thư mục')
        self.search.connect('search-changed',lambda *_:self.populate())
        bar.pack_start(self.search,False,False,0)
        button(bar,'Lưới / Danh sách',self.toggle)
        body=Gtk.Box(spacing=14);layout.pack_start(body,True,True,0)
        side=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=9)
        body.pack_start(side,False,False,0)
        for label,sub in [('Trang chủ',''),('Tải xuống','Downloads'),('Tài liệu','Documents'),('Hình ảnh','Pictures'),('Video','Videos'),('Desktop','Desktop')]:
            dest=Path.home()/sub
            if dest.is_dir():button(side,label,lambda dest=dest:self.goto(dest))
        button(side,'Mở Nemo',lambda:subprocess.Popen(['nemo',str(self.folder)]))
        self.scroll=Gtk.ScrolledWindow();self.scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        body.pack_start(self.scroll,True,True,0)
        preview=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=14)
        preview.set_size_request(220,-1);body.pack_end(preview,False,False,0)
        self.photo=Gtk.Image();preview.pack_start(self.photo,False,False,12)
        self.info=Gtk.Label(label='Chọn tệp để xem trước');self.info.set_line_wrap(True);self.info.set_max_width_chars(22)
        preview.pack_start(self.info,False,False,0)
        button(preview,'Mở',self.open_item)
        self.status=Gtk.Label();layout.pack_end(self.status,False,False,0)
        self.grid=True;self.folder=Path.home();self.entries=[];self.selected=None;self.generation=0
        self.goto(folder or self.folder)
    def toggle(self):
        self.grid=not self.grid;self.populate()
    def goto(self,path):
        try:items=sorted((x for x in path.iterdir() if not x.name.startswith('.')),key=lambda x:(not x.is_dir(),x.name.casefold()))
        except OSError as e:self.status.set_text(str(e));return
        self.folder=path.absolute();self.entries=items;self.path.set_text(str(self.folder));self.search.set_text('');self.populate()
    def populate(self):
        self.generation+=1;token=self.generation
        self.selected=None;self.photo.clear();self.info.set_text('Chọn tệp để xem trước')
        if self.scroll.get_child():self.scroll.get_child().destroy()
        view=Gtk.FlowBox() if self.grid else Gtk.ListBox()
        view.set_selection_mode(Gtk.SelectionMode.SINGLE);view.set_activate_on_single_click(False)
        if self.grid:
            view.set_max_children_per_line(5);view.set_min_children_per_line(1)
            view.connect('selected-children-changed',lambda v:self.pick(v.get_selected_children()[0].item) if v.get_selected_children() else None)
        else:view.connect('row-selected',lambda v,r:self.pick(r.item) if r else None)
        view.connect('child-activated' if self.grid else 'row-activated',lambda v,r:self.open_item(r.item))
        view.set_valign(Gtk.Align.START)
        self.scroll.add(view)
        items=[x for x in self.entries if self.search.get_text().casefold() in x.name.casefold()]
        self.status.set_text(str(len(items))+' mục')
        it=iter(items)
        def batch():
            if token!=self.generation:return False
            for _ in range(32):
                x=next(it,None)
                if x is None:return False
                row=Gtk.FlowBoxChild() if self.grid else Gtk.ListBoxRow();row.item=x
                b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL if self.grid else Gtk.Orientation.HORIZONTAL,spacing=7)
                img=Gtk.Image.new_from_icon_name('folder' if x.is_dir() else Gio.content_type_get_generic_icon_name(Gio.content_type_guess(x.name,None)[0]) or 'text-x-generic',Gtk.IconSize.DIALOG)
                img.set_pixel_size(43 if self.grid else 22);b.pack_start(img,False,False,0)
                title=Gtk.Label(label=x.name);title.set_ellipsize(3);title.set_max_width_chars(13 if self.grid else 46)
                b.pack_start(title,False,False,0);row.add(b);row.set_tooltip_text(x.name);view.add(row);row.show_all()
            return True
        GLib.idle_add(batch)
        self.scroll.show_all()
    def pick(self,path):
        self.selected=path;self.photo.clear()
        try:
            self.info.set_text(path.name+('\nThư mục' if path.is_dir() else f'\n{path.stat().st_size/1048576:.2f} MiB'))
            if path.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.gif','.bmp'):
                self.photo.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path),210,260,True))
            elif path.suffix.lower() in ('.mp4','.webm','.mkv','.mov','.avi'):
                data=Gio.File.new_for_path(str(path)).query_info('thumbnail::path',Gio.FileQueryInfoFlags.NONE,None)
                thumb=data.get_attribute_byte_string('thumbnail::path')
                if thumb:self.photo.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(thumb,210,260,True))
                else:self.photo.set_from_icon_name('video-x-generic',Gtk.IconSize.DIALOG)
        except (GLib.Error,OSError):pass
    def open_item(self,path=None):
        path=path or self.selected
        if not path:return
        if path.is_dir():self.goto(path)
        else:subprocess.Popen(['gio','open',str(path)])
if __name__=='__main__':
    import sys
    win=Explorer()
    if len(sys.argv)>1:win.search.set_text(sys.argv[1])
    win.connect('destroy',Gtk.main_quit);win.show_all();Gtk.main()
