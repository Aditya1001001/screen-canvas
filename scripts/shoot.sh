#!/usr/bin/env bash
# Screenshot every frame of a round and build one contact sheet per screen.
# Usage: shoot.sh <round-dir> <out-dir> <screens comma-separated> <iterations> [WxH]
# Example: shoot.sh docs/design/round5 /tmp/shots brief,threads 5 1320x900
set -euo pipefail
ROUND=$(cd "$1" && pwd); OUT=$2; IFS=',' read -ra SCREENS <<< "$3"; N=$4; SIZE=${5:-1320x900}
W=${SIZE%x*}; H=${SIZE#*x}
mkdir -p "$OUT"
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
command -v google-chrome >/dev/null 2>&1 && CHROME=google-chrome
for s in "${SCREENS[@]}"; do
  for v in $(seq 1 "$N"); do
    "$CHROME" --headless=new --disable-gpu --hide-scrollbars --window-size="$W,$H" \
      --virtual-time-budget=3000 --screenshot="$OUT/$s$v.png" \
      "file://$ROUND/app.html?frame=1&v=$v#$s" >/dev/null 2>&1
  done
done
python3 - "$OUT" "$N" "${SCREENS[@]}" <<'EOF'
import sys
from PIL import Image
out,n,screens=sys.argv[1],int(sys.argv[2]),sys.argv[3:]
cols=min(3,n);rows=(n+cols-1)//cols
for s in screens:
    ims=[Image.open(f'{out}/{s}{v}.png') for v in range(1,n+1)]
    W,H=ims[0].size
    sheet=Image.new('RGB',(W*cols,H*rows),(30,30,30))
    for i,im in enumerate(ims): sheet.paste(im,((i%cols)*W,(i//cols)*H))
    sheet.resize((W*cols//2,H*rows//2)).save(f'{out}/sheet_{s}.png')
    print(f'{out}/sheet_{s}.png')
EOF
