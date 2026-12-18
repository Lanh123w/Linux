#!/bin/bash
# Optional official Cốc Cốc repository. Keep the key scoped to this source.
set -euo pipefail
cd "$(dirname "$0")"
[[ $(dpkg --print-architecture) == amd64 ]] || { echo 'Gói này cần amd64'; exit 1; }
if [[ -f /etc/apt/sources.list.d/coccoc-browser.sources ]]; then
    sudo apt-get -o Dir::Etc::sourcelist=/etc/apt/sources.list.d/coccoc-browser.sources -o Dir::Etc::sourceparts=- update
    sudo apt-get --no-remove install -y coccoc-browser-stable
    /usr/bin/python3 -B register-chrome.py
    exit
fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
base=https://browser-linux.coccoc.com/deb
curl --proto '=https' -fsSL "$base/public.gpg" | gpg --batch --dearmor > "$tmp/key.gpg"
gpg --show-keys "$tmp/key.gpg" >/dev/null
key=/etc/apt/keyrings/coccoc-browser.gpg
list=/etc/apt/sources.list.d/coccoc-browser.list
echo "deb [arch=any signed-by=$key] $base/ stable main" > "$tmp/browser.list"
sudo install -d -m755 /etc/apt/keyrings
sudo install -m644 "$tmp/key.gpg" "$key"
sudo install -m644 "$tmp/browser.list" "$list"
sudo apt-get -o Dir::Etc::sourcelist="$list" -o Dir::Etc::sourceparts=- update
sudo apt-get --no-remove install -y coccoc-browser-stable
/usr/bin/python3 -B register-chrome.py
