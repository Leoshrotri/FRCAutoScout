#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if curl -sSf --max-time 2 http://127.0.0.1:8765/api/health 2>/dev/null | grep -q FRCAutoScout; then
  open http://127.0.0.1:8765/
  exit 0
fi
if ! command -v node >/dev/null && [ -d "$HOME/.nvm/versions/node" ]; then
  for bin in "$HOME"/.nvm/versions/node/*/bin;do export PATH="$bin:$PATH";done
fi
for tool in ffmpeg ffprobe node; do
  if ! command -v "$tool" >/dev/null;then echo "Install FFmpeg and Node 22 or newer and reopen this launcher.";exit 1;fi
done
if [ ! -x .venv/bin/python ];then
  python3 -m venv .venv
fi
if [ ! -e .venv/.installed ];then
  .venv/bin/python -m pip install -r auto/requirements.txt
  touch .venv/.installed
fi
.venv/bin/python auto/prepare.py
exec .venv/bin/python auto/server.py --open
