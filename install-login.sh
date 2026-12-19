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
if [ "${1:-}" = --remove ]; then
  rm -f "$dest/usr/share/xsessions/nova.desktop" "$dest/usr/local/bin/nova-login" "$base/xdg/autostart/nova-shell.desktop"
  for f in start.sh nova.py aurora.py runtime.py input_mode.py connections.py effects.py system_info.py session.py chrome_host.py explorer.py inbox.py city.png nova.svg; do rm -f "$base/$f"; done
  exit
fi
install -d "$base/xdg/autostart" "$dest/usr/local/bin" "$dest/usr/share/xsessions"
install -m644 nova.py aurora.py runtime.py input_mode.py connections.py effects.py system_info.py session.py chrome_host.py explorer.py inbox.py city.png nova.svg "$base/"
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
