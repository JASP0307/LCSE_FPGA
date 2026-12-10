#!/bin/bash
# Uso: build.sh fig1 [fig2 ...]  -> genera memoria/figuras/<fig>.drawio y su PNG
SP="$(cd "$(dirname "$0")" && pwd)"
FIG="$SP/.."
cd "$SP" || exit 1
for f in "$@"; do
  name=$(python -c "import re,sys;print(re.search(r'OUT\s*=\s*\"([^\"]+)\"', open('gen_$f.py',encoding='utf-8').read()).group(1))" 2>/dev/null)
  [ -z "$name" ] && name="${f}"
  python "gen_$f.py" "$FIG/$name.drawio" || exit 1
  "$LOCALAPPDATA/Programs/draw.io/draw.io.exe" -x -f png -s 3 -b 10 -o "$FIG/$name.png" "$FIG/$name.drawio" 2>&1 | tail -1
done
