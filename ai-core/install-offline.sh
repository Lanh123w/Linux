#!/bin/bash
set -euo pipefail
test "$(id -u)" != 0
umask 077
dst="$HOME/.local/share/nova-ai"
mkdir -p "$dst/bin"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
curl -fLsS https://codeload.github.com/ggml-org/llama.cpp/tar.gz/refs/tags/b5046 -o llama.tar.gz
echo '694c69e7975a5950797e068d896c1fbafc45269c03164a64ae49754273eb5e4d  llama.tar.gz'|sha256sum -c
tar xzf llama.tar.gz
cmake -S llama.cpp-b5046 -B build -DLLAMA_CURL=OFF -DCMAKE_BUILD_TYPE=Release -DCMAKE_BUILD_RPATH_USE_ORIGIN=ON
cmake --build build --target llama-cli -j3
cp build/bin/{llama-cli,*.so*} "$dst/bin/"
curl -fLsS https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf -o qwen.gguf
echo '74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db  qwen.gguf' |sha256sum -c
mv qwen.gguf "$dst/"
