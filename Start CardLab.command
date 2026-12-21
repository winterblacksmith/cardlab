#!/bin/zsh
set -e
cd "$(dirname "$0")"
url=http://127.0.0.1:8765/
if curl -fsS "$url" 2>/dev/null | grep -q '<title>CardLab'; then
  open "$url"
  exit 0
fi
python_bin=/opt/homebrew/bin/python3
if [[ ! -x "$python_bin" ]]; then python_bin=python3; fi
make backend/app/libcardlab.so
echo 'Keep this window open while playing CardLab. Press Control+C to stop.'
(
  for n in {1..50}; do
    if curl -fsS "$url" 2>/dev/null | grep -q '<title>CardLab'; then
      open "$url"
      exit 0
    fi
    sleep 0.2
  done
) &
exec "$python_bin" backend/web.py
