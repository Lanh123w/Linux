#!/bin/sh
set -eu
cd "$(dirname "$0")"
test "$(id -u)" != 0
cargo test --locked -j 2
cargo build --release --locked -j 2
install -Dm755 target/release/nova-ai "$HOME/.local/bin/nova-ai"
install -Dm644 nova-ai.service "${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/nova-ai.service"
dest="$HOME/.local/share/nova-ai"
mkdir -p "$dest" "$HOME/.local/share/applications"
install -m644 center/*.py "$dest/"
install -m644 ../nova.svg "$dest/"
cat > "$HOME/.local/share/applications/nova-ai.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=NOVA AI Control Center
Exec=/usr/bin/python3 -B "$dest/main.py"
Icon=$dest/nova.svg
Categories=Utility;
DESKTOP
systemctl --user daemon-reload
systemctl --user enable --now nova-ai.service
systemctl --user restart nova-ai.service
