#!/bin/sh
set -eu
cd "$(dirname "$0")"
dest=""
if [ "${1:-}" = --stage ]; then
  dest="${2:?Missing staging directory}"
  case "$dest" in /*) ;; *) exit 2;; esac
elif [ "$(id -u)" != 0 ]; then
  echo 'Chạy sudo bash install-login.sh trong Terminal trên máy Mint.'
  exit 1
fi
base="$dest/usr/local/share/nova"
motion="$dest/usr/share/cinnamon/extensions/nova-motion@nova"
if [ "${1:-}" = --remove ]; then
  for scene in polar sunset orbit;do rm -f "$base/wallpapers/$scene.jpg";done
  rmdir "$base/wallpapers" 2>/dev/null || :
  rm -f "$motion/extension.js" "$motion/metadata.json"
  rmdir "$motion" 2>/dev/null || :
  # Leave user additions and customized resources intact.
  /usr/bin/python3 -B - <<'PYTHON'
import design,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp)
    design.build(root)
    for src in sorted(root.rglob('*'),reverse=True):
        dst=Path('/usr/share')/src.relative_to(root)
        if dst.is_symlink() or dst.resolve()!=dst:continue
        if src.is_file() and dst.is_file() and src.read_bytes()==dst.read_bytes():
            dst.unlink()
        elif src.is_dir() and len(src.relative_to(root).parts)>=2:
            try:dst.rmdir()
            except OSError:pass
PYTHON
  rm -f "$dest/usr/share/xsessions/nova.desktop" "$dest/usr/local/bin/nova-login" "$base/xdg/autostart/nova-shell.desktop"
  for f in start.sh nova.py landscapes.py aurora.py runtime.py input_mode.py connections.py effects.py system_info.py session.py chrome_host.py explorer.py inbox.py city.png nova.svg; do rm -f "$base/$f"; done
  exit
fi
install -d "$base/wallpapers"
for scene in polar sunset orbit;do install -m644 "wallpapers/$scene.jpg" "$base/wallpapers/";done
install -d "$motion"
install -m644 nova-motion@nova/extension.js nova-motion@nova/metadata.json "$motion/"
install -d "$base/xdg/autostart" "$dest/usr/local/bin" "$dest/usr/share/xsessions"
/usr/bin/python3 -B design.py "$dest/usr/share"
install -m644 nova.py landscapes.py aurora.py runtime.py input_mode.py connections.py effects.py system_info.py session.py chrome_host.py explorer.py inbox.py city.png nova.svg "$base/"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
/usr/bin/python3 -B lock-art.py "$tmp"
install -d "$base/lock-art"
install -m644 "$tmp"/[0-9].jpg "$base/lock-art/"
install -m644 "$tmp/greeter.jpg" "$base/greeter.jpg"
install -m755 start.sh "$base/"
install -m755 login/nova-login "$dest/usr/local/bin/"
install -m644 login/nova-shell.desktop "$base/xdg/autostart/"
install -m644 login/nova.desktop "$dest/usr/share/xsessions/"
