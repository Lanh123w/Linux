#!/bin/sh
set -eu
gsettings set org.freedesktop.ibus.general use-system-keyboard-layout true
gsettings set org.freedesktop.ibus.general use-global-engine true
mkdir -p "$HOME/.local/bin" "$HOME/.config/autostart"
install -m755 unikey-login.sh "$HOME/.local/bin/nova-unikey"
cat > "$HOME/.config/autostart/nova-unikey.desktop" <<ENTRY
[Desktop Entry]
Type=Application
Name=NOVA UniKey
Exec="$HOME/.local/bin/nova-unikey"
Terminal=false
ENTRY
if [ ! -e "$HOME/.config/autostart/ibus-unikey.desktop" ]; then
    im-config -n ibus
    cat > "$HOME/.config/autostart/ibus-unikey.desktop" <<ENTRY
[Desktop Entry]
Type=Application
Name=IBus UniKey
Exec=ibus-daemon -dx --cache=refresh
ENTRY
fi
