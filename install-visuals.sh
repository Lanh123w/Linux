#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
target=/usr/share/plymouth/themes/nova
original=/usr/share/plymouth/themes/mint-logo
config=/etc/lightdm/slick-greeter.conf
backup=/var/backups/nova-visuals
restore() {
    if sudo test -f "$backup/greeter.absent";then
        sudo rm -f "$config"
    else
        sudo cp -p "$backup/greeter.conf" "$config"
    fi
    sudo update-alternatives --set default.plymouth "$(sudo cat "$backup/theme")"
    if [[ $(sudo cat "$backup/mode") == auto ]];then sudo update-alternatives --auto default.plymouth;fi
    sudo update-initramfs -u -k all
}
if [[ ${1:-} == --restore ]]; then restore; exit; fi
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
theme="$temp/theme"
mkdir -p "$theme"
/usr/bin/python3 -B boot-art.py "$theme"
sed -e 's|Name=Mint Logo|Name=NOVA OS|' -e 's|Linux Mint logo|NOVA logo|' -e "s|ImageDir=.*|ImageDir=$target|" -e 's/BackgroundStartColor=.*/BackgroundStartColor=0x03051a/' -e 's/BackgroundEndColor=.*/BackgroundEndColor=0x110c30/' -e 's/ProgressBarForegroundColor=.*/ProgressBarForegroundColor=0x48ddff/' "$original/mint-logo.plymouth" > "$theme/nova.plymouth"
cp "$original"/{bullet,capslock,entry,keyboard,keymap-render,lock}.png "$theme/"
for n in {1..36};do
    printf -v a '%04d' "$n";printf -v b '%04d' "$((1+(n-1)*2))"
    cp "$theme/throbber-$b.png" "$theme/animation-$a.png"
done
test -s "$theme/throbber-0090.png"
test -r /usr/share/themes/Mint-Y-Dark-Purple/gtk-3.0/gtk.css
/usr/bin/python3 - "$config" "$temp/greeter.conf" <<'PY'
import sys,configparser
cfg=configparser.ConfigParser(interpolation=None,strict=False)
cfg.optionxform=str
cfg.read(sys.argv[1])
if 'Greeter' not in cfg:cfg.add_section('Greeter')
cfg['Greeter'].update({'background':'/usr/local/share/nova/greeter.jpg','background-color':'#080b25',
    'draw-user-backgrounds':'false','draw-grid':'false','theme-name':'Mint-Y-Dark-Purple',
    'show-clock':'true','content-align':'left','clock-format':'%a   %d / %m     %H:%M'})
with open(sys.argv[2],'w') as f:cfg.write(f,space_around_delimiters=False)
PY
if [[ ${1:-} == --stage ]];then
    dest=${2:?}
    bash install-login.sh --stage "$dest"
    install -d "$dest$target" "$dest/etc/lightdm"
    install -m644 "$theme"/* "$dest$target/"
    install -m644 "$temp/greeter.conf" "$dest$config"
    exit
fi
sudo -v
sudo install -d -m700 "$backup"
if ! sudo test -f "$backup/greeter.conf" && ! sudo test -e "$backup/greeter.absent";then
    readlink -f /etc/alternatives/default.plymouth | sudo tee "$backup/theme" >/dev/null
    update-alternatives --query default.plymouth | awk '/^Status:/{print $2}' | sudo tee "$backup/mode" >/dev/null
    if [[ -f $config ]]; then sudo cp -p "$config" "$backup/greeter.conf";else sudo touch "$backup/greeter.absent";fi
fi
sudo bash install-login.sh
sudo install -d -m755 "$target"
sudo install -m644 "$theme"/* "$target/"
sudo install -m644 "$temp/greeter.conf" "$config"
sudo update-alternatives --install /usr/share/plymouth/themes/default.plymouth default.plymouth "$target/nova.plymouth" 105
sudo update-alternatives --set default.plymouth "$target/nova.plymouth"
# Keep the older kernel's initramfs as a fallback.
kernel=$(basename "$(readlink -f /boot/initrd.img)")
kernel=${kernel#initrd.img-}
[[ -f /boot/initrd.img-$kernel ]] || kernel=$(uname -r)
sudo update-initramfs -u -k "$kernel"
sudo lsinitramfs "/boot/initrd.img-$kernel" | grep 'themes/nova/throbber-0090.png$'
