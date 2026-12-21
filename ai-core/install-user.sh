#!/bin/sh
set -eu
cd "$(dirname "$0")"
test "$(id -u)" != 0
cargo test --locked -j 2
cargo build --release --locked -j 2
install -Dm755 target/release/nova-ai "$HOME/.local/bin/nova-ai"
install -Dm644 nova-ai.service "${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/nova-ai.service"
