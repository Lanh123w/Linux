#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
target=/usr/share/plymouth/themes/nova
original=/usr/share/plymouth/themes/mint-logo
config=/etc/lightdm/slick-greeter.conf
backup=/var/backups/nova-visuals
if [[ ${1:-} == --restore ]];then
    sudo cp -p "$backup/greeter.conf" "$config"
    sudo update-alternatives --set default.plymouth "$(sudo cat "$backup/theme")"
    if [[ $(sudo cat "$backup/mode") == auto ]];then sudo update-alternatives --auto default.plymouth;fi
    sudo update-initramfs -u -k "$(uname -r)"
    exit
fi
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
/usr/bin/python3 -B boot-art.py "$temp"
sed -e 's|Name=Mint Logo|Name=NOVA OS|' -e 's|Linux Mint logo|NOVA logo|' -e "s|ImageDir=.*|ImageDir=$target|" -e 's/BackgroundStartColor=.*/BackgroundStartColor=0x03051a/' -e 's/BackgroundEndColor=.*/BackgroundEndColor=0x110c30/' -e 's/ProgressBarForegroundColor=.*/ProgressBarForegroundColor=0x48ddff/' "$original/mint-logo.plymouth" > "$temp/nova.plymouth"
test -r "$config"
test -r "$original/lock.png"
test -r /usr/share/themes/Mint-Y-Dark-Purple/gtk-3.0/gtk.css
sudo -v
sudo install -d -m 700 "$backup"
if ! sudo test -f "$backup/greeter.conf";then
    readlink -f /etc/alternatives/default.plymouth | sudo tee "$backup/theme" >/dev/null
    update-alternatives --query default.plymouth | awk '/^Status:/{print $2}' | sudo tee "$backup/mode" >/dev/null
    sudo cp -p "$config" "$backup/greeter.conf"
fi
sudo bash install-login.sh
sudo install -d -m755 "$target"
sudo install -m644 "$original"/{bullet,capslock,entry,keyboard,keymap-render,lock}.png "$temp"/*.png "$temp/nova.plymouth" "$target/"
for n in {1..36};do printf -v a '%04d' "$n"; printf -v b '%04d' "$(( (n-1)%30+1 ))"; echo "$a $b";done | sudo bash -c 'set -e; cd /usr/share/plymouth/themes/nova; while read -r a b;do cp "throbber-$b.png" "animation-$a.png";done'
sudo sed -i -e 's|^background=.*|background=/usr/local/share/nova/city.png|' -e 's/^background-color=.*/background-color=#080b25/' -e 's/^theme-name=.*/theme-name=Mint-Y-Dark-Purple/' "$config"
sudo update-alternatives --install /usr/share/plymouth/themes/default.plymouth default.plymouth "$target/nova.plymouth" 105
sudo update-alternatives --set default.plymouth "$target/nova.plymouth"
sudo update-initramfs -u -k "$(uname -r)"
sudo lsinitramfs "/boot/initrd.img-$(uname -r)" | grep 'themes/nova/nova.plymouth$'
