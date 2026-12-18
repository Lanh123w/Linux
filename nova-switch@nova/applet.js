const Applet = imports.ui.applet;
const Util = imports.misc.util;
class NovaSwitch extends Applet.IconApplet {
    constructor(metadata, orientation, height, id) {
        super(orientation, height, id);
        this.set_applet_icon_path(metadata.path + '/nova.svg');
        this.set_applet_tooltip('Chuyển sang NOVA OS');
    }
    on_applet_clicked() {
        Util.spawn(['gtk-launch','nova-os-switch']);
    }
}
function main(metadata, orientation, height, id) {
    return new NovaSwitch(metadata, orientation, height, id);
}
