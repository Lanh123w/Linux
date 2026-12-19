"""Local file browser with thumbnail and media preview."""
import gi,os,subprocess
from pathlib import Path
gi.require_version('Gtk','3.0')
from gi.repository import Gtk, Gio, GLib, GdkPixbuf, Gdk

def glass_menu(owner,event,actions):
    """Capture only a small patch before the popup maps, then blur at 1/4 resolution."""
    from PIL import Image,ImageFilter
    menu=Gtk.Menu()
    menu.set_name('novaContext')
    menu.attach_to_widget(owner,None)
    css=Gtk.CssProvider()
    css.load_from_data(b"""
        #novaContext {background:rgba(10,15,42,.75);border:1px solid #747aca;
                      border-radius:14px;padding:6px;}
        #novaContext menuitem {padding:9px 15px;border-radius:8px;color:#ecf6ff;}
        #novaContext menuitem:hover {background:linear-gradient(110deg,#6540ce,#226999);}
        #novaContext label {color:#edf6ff;}
    """)
    def style(widget):widget.get_style_context().add_provider(css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    style(menu)
    for label,action in actions:
        choice=Gtk.MenuItem.new_with_label(label)
        style(choice);style(choice.get_child())
        choice.connect('activate',lambda _,fn=action:fn())
        menu.append(choice)
    menu.show_all()
    w,h=menu.get_preferred_size()[1].width,menu.get_preferred_size()[1].height
    root=Gdk.get_default_root_window()
    x=max(0,int(event.x_root)-w-24);y=max(0,int(event.y_root)-h-24)
    width=min(root.get_width()-x,2*w+48);height=min(root.get_height()-y,2*h+48)
    patch=Gdk.pixbuf_get_from_window(root,x,y,width,height) if width>0 and height>0 else None
    if patch:
        size=(max(1,width//4),max(1,height//4))
        small=patch.scale_simple(*size,GdkPixbuf.InterpType.BILINEAR)
        mode='RGBA' if small.get_has_alpha() else 'RGB'
        img=Image.frombytes(mode,size,small.get_pixels(),'raw',mode,small.get_rowstride()).convert('RGB')
        raw=GLib.Bytes.new(img.filter(ImageFilter.GaussianBlur(4)).tobytes())
        blur=GdkPixbuf.Pixbuf.new_from_bytes(raw,GdkPixbuf.Colorspace.RGB,False,8,*size,size[0]*3)
        def paint(widget,c):
            from math import pi
            _,mx,my=widget.get_window().get_origin()
            a=widget.get_allocation()
            c.save()
            for i,(u,v) in enumerate([(a.width-14,14),(a.width-14,a.height-14),(14,a.height-14),(14,14)]):
                c.arc(u,v,14,(i-1)*pi/2,i*pi/2)
            c.close_path();c.clip()
            c.translate(x-mx,y-my);c.scale(width/size[0],height/size[1])
            Gdk.cairo_set_source_pixbuf(c,blur,0,0);c.paint();c.restore()
            Gtk.render_background(widget.get_style_context(),c,0,0,a.width,a.height)
            Gtk.render_frame(widget.get_style_context(),c,0,0,a.width,a.height)
            for child in widget.get_children():widget.propagate_draw(child,c)
            return True
        menu.connect('draw',paint)
    menu.connect('selection-done',lambda m:GLib.idle_add(m.destroy))
    menu.popup_at_pointer(event)
    return menu

class Explorer(Gtk.Window):
    def __init__(self,folder=None):
        super().__init__(title='NOVA  •  Tệp')
        self.set_default_size(1050,640)
        self.set_position(Gtk.WindowPosition.MOUSE)
        self.set_name('novaFiles')
        css=Gtk.CssProvider()
        self.set_icon_name('system-file-manager')
        title=Gtk.HeaderBar(title='NOVA    /    Tệp',show_close_button=True)
        self.set_titlebar(title)
        self.history=[]
        css.load_from_data(b"""
        #novaFiles, #novaFiles viewport, #novaFiles scrolledwindow, #novaFiles list {background:#090f24;color:#e9efff;}
        #novaFiles headerbar {background:linear-gradient(105deg,#111938,#302261,#102d49);border-bottom:1px solid #6052a2;}
        #novaFiles #rail, #novaFiles #detail {background:linear-gradient(155deg,#1b2350,#101734);border:1px solid #354372;border-radius:18px;padding:12px;}
        #novaFiles button:not(.titlebutton), #novaFiles entry {border:1px solid #364876; background:#182247; color:#dceaff; border-radius:10px; padding:8px;}
        #novaFiles #rail button {background:transparent;border-color:transparent;}
        #novaFiles #rail button:checked, #novaFiles #rail button:hover, #novaFiles button:hover,
        #novaFiles row:selected, #novaFiles flowboxchild:selected {background:linear-gradient(110deg,#573eae,#1f5589);}
        #novaFiles label {color:#e9efff;}
        #novaFiles #accent {color:#81e5ff;font-size:11px;font-weight:bold;letter-spacing:2px;}
        #novaFiles row, #novaFiles flowboxchild {border-radius:12px;padding:9px;background:#111934;border:1px solid #222f56;}
        #novaFiles flowboxchild:hover, #novaFiles row:hover {border-color:#9683ff;}
        """)
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        layout=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12)
        layout.set_border_width(15);self.add(layout)
        bar=Gtk.Box(spacing=8);layout.pack_start(bar,False,False,0)
        def button(container,label,fn):
            b=Gtk.Button(label=label);b.connect('clicked',lambda *_:fn());container.pack_start(b,False,False,0)
        self.back=Gtk.Button.new_from_icon_name('go-previous-symbolic',Gtk.IconSize.BUTTON)
        self.back.set_tooltip_text('Quay lại')
        self.back.connect('clicked',lambda *_:self.goto(self.history.pop(),False) if self.history else None)
        bar.pack_start(self.back,False,False,0)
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
        side.set_name('rail')
        self.places={}
        def heading(box,text):
            label=Gtk.Label(label=text,xalign=0);label.set_name('accent')
            box.pack_start(label,False,False,6)
        heading(side,'THƯ VIỆN')
        for label,sub,icon in [('Trang chủ',None,'user-home'),('Tải xuống','DOWNLOAD','folder-download'),
                ('Tài liệu','DOCUMENTS','folder-documents'),('Hình ảnh','PICTURES','folder-pictures'),
                ('Video','VIDEOS','folder-videos'),('Âm nhạc','MUSIC','folder-music'),('Desktop','DESKTOP','folder-desktop')]:
            path=GLib.get_user_special_dir(getattr(GLib.UserDirectory,'DIRECTORY_'+sub)) if sub else str(Path.home())
            if not path or not Path(path).is_dir() or Path(path) in self.places:continue
            dest=Path(path)
            btn=Gtk.Button(label=label)
            btn.set_image(Gtk.Image.new_from_icon_name(icon,Gtk.IconSize.LARGE_TOOLBAR))
            btn.set_always_show_image(True);btn.set_alignment(0,.5)
            btn.connect('clicked',lambda _,target=dest:self.goto(target))
            self.places[dest]=btn
            side.pack_start(btn,False,False,0)
        button(side,'Mở Nemo',lambda:subprocess.Popen(['nemo',str(self.folder)]))
        self.scroll=Gtk.ScrolledWindow();self.scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        body.pack_start(self.scroll,True,True,0)
        preview=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=14)
        preview.set_name('detail')
        heading(preview,'XEM TRƯỚC')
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
    def goto(self,path,remember=True):
        try:items=sorted((x for x in path.iterdir() if not x.name.startswith('.')),key=lambda x:(not x.is_dir(),x.name.casefold()))
        except OSError as e:self.status.set_text(str(e));return
        if remember and self.folder!=path.absolute():
            self.history=(self.history+[self.folder])[-64:]
        self.back.set_sensitive(bool(self.history))
        for dest,btn in self.places.items():
            if dest==path.absolute():btn.set_state_flags(Gtk.StateFlags.CHECKED,False)
            else:btn.unset_state_flags(Gtk.StateFlags.CHECKED)
        self.folder=path.absolute();self.entries=items;self.path.set_text(str(self.folder));self.search.set_text('');self.populate()
    def populate(self):
        self.generation+=1;token=self.generation
        self.selected=None;self.photo.clear();self.info.set_text('Chọn tệp để xem trước')
        if self.scroll.get_child():self.scroll.get_child().destroy()
        view=Gtk.FlowBox() if self.grid else Gtk.ListBox()
        view.set_property("border-width",4)
        view.set_selection_mode(Gtk.SelectionMode.SINGLE);view.set_activate_on_single_click(False)
        if self.grid:
            view.set_column_spacing(8);view.set_row_spacing(8)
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
                events=Gtk.EventBox()
                events.set_visible_window(False)
                events.connect('button-press-event',lambda _,ev,r=row:self.context(r,ev))
                b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL if self.grid else Gtk.Orientation.HORIZONTAL,spacing=7)
                img=Gtk.Image.new_from_icon_name('folder' if x.is_dir() else Gio.content_type_get_generic_icon_name(Gio.content_type_guess(x.name,None)[0]) or 'text-x-generic',Gtk.IconSize.DIALOG)
                img.set_pixel_size(43 if self.grid else 22);b.pack_start(img,False,False,0)
                title=Gtk.Label(label=x.name);title.set_ellipsize(3);title.set_max_width_chars(13 if self.grid else 46)
                b.pack_start(title,False,False,0);events.add(b);row.add(events);row.set_tooltip_text(x.name);view.add(row);row.show_all()
            return True
        GLib.idle_add(batch)
        self.scroll.show_all()
    def context(self,row,event):
        if event.button!=3:return False
        path=row.item
        if self.grid:row.get_parent().select_child(row)
        else:row.get_parent().select_row(row)
        glass_menu(self,event,[
            ('Mở',lambda:self.open_item(path)),
            ('Sao chép đường dẫn',lambda:Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(str(path),-1)),
            ('Mở thư mục chứa',lambda:subprocess.Popen(['nemo',str(path.parent)])),
            ('Làm mới',lambda:self.goto(self.folder))])
        return True
    def pick(self,path):
        self.selected=path
        self.photo.set_from_icon_name('folder' if path.is_dir() else 'text-x-generic',Gtk.IconSize.DIALOG)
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
