#!/usr/bin/env bash
# One-time setup per session: python deps + Piper voices (from GitHub, Hugging Face is usually blocked).
# Usage: bash setup.sh [voice ...]   default voices: en_US-ryan-high en_US-lessac-high
set -e
pip install --break-system-packages -q piper-tts soundfile numpy scipy pillow playwright 2>&1 | grep -v -i warning || true
python3 -c "from playwright.sync_api import sync_playwright as s; p=s().start(); p.chromium.launch().close(); p.stop()" 2>/dev/null \
  || python3 -m playwright install chromium
command -v ffmpeg >/dev/null || { echo "ffmpeg missing"; exit 1; }
VOICES=("$@"); [ ${#VOICES[@]} -eq 0 ] && VOICES=(en_US-ryan-high en_US-lessac-high)
D=~/.cache/reels/voices; mkdir -p $D; cd $D
for v in "${VOICES[@]}"; do
  [ -f vits-piper-$v/$v.onnx ] && { echo "voice ok: $v"; continue; }
  curl -sfL -m 300 -o vits-piper-$v.tar.bz2 https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-$v.tar.bz2 \
    && tar xjf vits-piper-$v.tar.bz2 && rm vits-piper-$v.tar.bz2 && echo "voice ok: $v" || echo "voice FAILED: $v"
done
