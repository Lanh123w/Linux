#!/bin/bash
# Run as the desktop user. Only system installation needs sudo.
set -euo pipefail
cd "$(dirname "$0")"
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
if ((EUID==0));then echo 'Hãy chạy bash install.sh bằng tài khoản desktop, không thêm sudo.';exit 1;fi
. /etc/os-release
desktop=${XDG_CURRENT_DESKTOP:-}
if [[ $ID != linuxmint || ${XDG_SESSION_TYPE:-} != x11 || ${desktop,,} != *cinnamon* ]];then
    echo 'Cần đăng nhập Linux Mint Cinnamon X11 rồi mở Terminal.'; exit 1
fi
case ${1:-} in ''|--check) ;; *) echo 'bash install.sh [--check]';exit 1;; esac
echo '1/4 • Kiểm tra Cinnamon, LightDM và thư viện'
test -x /usr/bin/cinnamon-session-cinnamon
test -d /etc/lightdm
packages=(x11-apps python3-gi python3-gi-cairo python3-cairo python3-xlib python3-dbus gir1.2-gtk-3.0
 gir1.2-wnck-3.0 gir1.2-gstreamer-1.0 gstreamer1.0-x gstreamer1.0-plugins-good
 gstreamer1.0-plugins-base gnome-screenshot gnome-calendar libnotify-bin pulseaudio-utils
 ddcutil python3-pil bluez blueman ibus gir1.2-ibus-1.0 im-config network-manager curl power-profiles-daemon mint-themes plymouth slick-greeter
 fonts-dejavu-core xdg-user-dirs desktop-file-utils initramfs-tools)
if [[ ! -x "$HOME/.local/opt/unikey/engine" ]];then packages+=(ibus-unikey);fi
missing=()
for pkg in "${packages[@]}";do
    if [[ $(dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null || :) != 'install ok installed' ]];then missing+=("$pkg");fi
done
if (("${#missing[@]}"));then
    echo "Cần cài ${missing[*]}"
    [[ ${1:-} != --check ]] || exit 1
    sudo apt-get update
    sudo apt-get --no-remove install -y "${missing[@]}"
fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
echo '2/4 • Kiểm tra mã nguồn và bộ cài'
/usr/bin/python3 -B - <<'PY'
from pathlib import Path
import gi,cairo,dbus,Xlib,json
for p in Path('.').glob('*.py'):compile(p.read_text(),str(p),'exec')
for p in Path('.').glob('*/*.json'):json.loads(p.read_text())
from gi.repository import GLib
GLib.Variant("(s)",("nova",))
GLib.Variant("(b)",(True,))
gi.require_version('Gtk','3.0')
gi.require_version('Wnck','3.0')
gi.require_version('Gst','1.0')
from gi.repository import Gtk,Wnck,Gst
Gst.init(None)
for name in ('ximagesrc','vp8enc','webmmux'):
    if not Gst.ElementFactory.find(name):raise SystemExit('Thiếu GStreamer '+name)
PY
for file in nova.py landscapes.py aurora.py system_info.py city.png; do test -s "$file"; done
desktop-file-validate login/*.desktop
for f in start.sh install-login.sh install-visuals.sh login/nova-login;do bash -n "$f";done
if [[ ${1:-} == --check ]];then
    bash install-visuals.sh --stage "$tmp"
    for file in nova.py landscapes.py aurora.py system_info.py city.png; do cmp "$file" "$tmp/usr/local/share/nova/$file"; done
    for scene in polar sunset orbit;do cmp "wallpapers/$scene.jpg" "$tmp/usr/local/share/nova/wallpapers/$scene.jpg";done
    /usr/bin/python3 -B check-v2.py
    test -x "$tmp/usr/local/share/nova/start.sh"
    test -s "$tmp/usr/share/cinnamon/extensions/nova-motion@nova/extension.js"
    test -s "$tmp/usr/share/cinnamon/extensions/nova-motion@nova/metadata.json"
    test -s "$tmp/usr/share/themes/NOVA-Prism/gtk-3.0/gtk.css"
    test -s "$tmp/usr/share/icons/NOVA-Neon/cursors/left_ptr"
    test -s "$tmp/usr/share/icons/NOVA-Prism/scalable/folder.svg"
    for sound in login notification logout;do test -s "$tmp/usr/share/sounds/NOVA-Prism/$sound.wav";done
    test -f "$tmp/usr/share/xsessions/nova.desktop"
    test -s "$tmp/usr/share/plymouth/themes/nova/throbber-0090.png"
    echo 'Kiểm tra thành công. Chưa thay đổi hệ thống.';exit
fi
echo '3/4 • Cài NOVA, màn hình đăng nhập và hiệu ứng khởi động'
bash install-visuals.sh
sh setup-input.sh
echo '4/4 • Cài nút chuyển đổi, phím tắt và chọn phiên NOVA'
/usr/local/share/nova/start.sh --install
for helper in panel-button.py shortcuts.py register-chrome.py;do python3 -B "$helper";done
mkdir -p "$HOME/.local/share/nova-chrome" "$HOME/.config/nova-os"
install -m644 nova-chrome/{manifest.json,worker.js} "$HOME/.local/share/nova-chrome/"
if [[ ! -e "$HOME/.config/nova-os/settings.json" ]];then
    install -m600 defaults.json "$HOME/.config/nova-os/settings.json"
fi
python3 -B - <<'PY'
import os,configparser,shutil
from pathlib import Path
from gi.repository import Gio,GLib
p=Path.home()/'.dmrc'
backup=Path.home()/'.config/nova-os/dmrc.original'
if p.exists() and not backup.exists():shutil.copy2(p,backup)
cfg=configparser.ConfigParser(interpolation=None)
cfg.optionxform=str
cfg.read(p)
if not cfg.has_section('Desktop'):cfg.add_section('Desktop')
cfg['Desktop']['Session']='nova'
bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
bus.call_sync('org.freedesktop.Accounts','/org/freedesktop/Accounts/User'+str(os.getuid()),
    'org.freedesktop.Accounts.User','SetXSession',GLib.Variant('(s)',('nova',)),None,
    Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION,30000,None)
with p.open('w') as f:cfg.write(f,space_around_delimiters=False)
PY
echo 'Đã cài NOVA OS. Đăng xuất rồi đăng nhập để dùng, hoặc khởi động lại để xem logo.'
echo "Mở tab nhạc bằng ảnh bìa cần nạp một lần tại chrome://extensions → Load unpacked → $HOME/.local/share/nova-chrome"
