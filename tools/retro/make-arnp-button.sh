#!/usr/bin/env bash
# Builds an animated 88x31 "ARNP" button in the site's teal palette.
# Usage: tools/retro/make-arnp-button.sh <VT323-Regular.ttf> <out.gif> <workdir>
# Needs ImageMagick 7. VT323 (OFL): https://fonts.google.com/specimen/VT323
# Edit MSG below to change the scrolling text.
set -euo pipefail
FONT=$1; OUT=$2; W=$3
mkdir -p "$W"; rm -f "$W"/f*.png

VOID='#000000'; PANEL='#04090a'; INK='#0c1413'
ACC='#19d9c7'; HOT='#27fff0'; DIM='#0e8f84'
BRD='#115f59'; BHI='#1aa89b'; SHD='#06302d'

# ---- static frame: double outset bevel + inset icon well -------------------
base() {  # $1 = out, $2 = text-area bg
  magick -size 88x31 xc:"$VOID" \
    -fill none \
    -stroke "$BHI" -draw 'line 0,0 87,0' -draw 'line 0,0 0,30' \
    -stroke "$SHD" -draw 'line 87,0 87,30' -draw 'line 0,30 87,30' \
    -stroke "$ACC" -draw 'line 1,1 86,1' -draw 'line 1,1 1,29' \
    -stroke "$BRD" -draw 'line 86,1 86,29' -draw 'line 1,29 86,29' \
    -stroke none -fill "$2" -draw 'rectangle 2,2 85,28' \
    -fill "$PANEL" -draw 'rectangle 4,4 25,26' \
    -stroke "$SHD" -draw 'line 3,3 26,3' -draw 'line 3,3 3,27' \
    -stroke "$BHI" -draw 'line 26,3 26,27' -draw 'line 3,27 26,27' \
    "$1"
}
base "$W/base.png" "$VOID"
base "$W/base-inv.png" "$ACC"

SPIN=('|' '/' '-' '\\')
n=0
frame() {  # $1 = delay(1/100s); rest = magick ops applied to base
  local d=$1; shift
  local f; f=$(printf '%s/f%03d.png' "$W" "$n")
  magick "$W/base.png" "$@" "$f"
  echo "$d" > "$f.delay"
  n=$((n + 1))
}
icon() {  # spinner glyph in the well, index $1
  local g=${SPIN[$(( $1 % 4 ))]}
  echo -font "$FONT" -pointsize 24 +antialias -fill "$HOT" -annotate +10+22 "$g"
}
txt() {  # $1 text, $2 color
  echo -font "$FONT" -pointsize 24 +antialias -fill "$2" -annotate +32+22 "$1"
}

# 1) typewriter intro with block cursor
s=0
for t in '' 'A' 'AR' 'ARN' 'ARNP'; do
  cx=$((34 + ${#t} * 10))
  if [[ -n $t ]]; then tx=($(txt "$t" "$ACC")); else tx=(); fi
  frame 14 $(icon $s) "${tx[@]}" -fill "$ACC" -draw "rectangle $cx,9 $((cx+6)),22"
  s=$((s + 1))
done

# 2) blinking cursor, spinner keeps turning
for i in 1 2 3 4 5 6; do
  if (( i % 2 )); then cur=(-fill "$ACC" -draw 'rectangle 74,9 80,22'); else cur=(); fi
  frame 28 $(icon $s) $(txt 'ARNP' "$ACC") "${cur[@]}"
  s=$((s + 1))
done

# 3) glitch burst: slice tears, invert flash, hot-teal ghost
GL="$W/glitch-src.png"
magick "$W/base.png" $(icon $s) $(txt 'ARNP' "$ACC") "$GL"
frame 6 "$GL" -composite \( "$GL" -crop 88x6+0+9 +repage \) -geometry +5+9 -composite \
                  \( "$GL" -crop 88x4+0+18 +repage \) -geometry -4+18 -composite
magick "$W/base-inv.png" $(icon $s | sed "s/$HOT/$VOID/") -font "$FONT" -pointsize 24 +antialias \
  -fill "$VOID" -annotate +32+22 'ARNP' "$(printf '%s/f%03d.png' "$W" "$n")"
echo 7 > "$(printf '%s/f%03d.png' "$W" "$n").delay"; n=$((n + 1))
frame 5 $(icon $s) $(txt 'ARNP' "$HOT") -font "$FONT" -pointsize 24 +antialias \
        -fill "$DIM" -annotate +34+21 'ARNP' -fill "$HOT" -annotate +31+22 'ARNP'
frame 5 "$GL" -composite \( "$GL" -crop 88x8+0+12 +repage \) -geometry -6+12 -composite
frame 4 -fill "$INK" -draw 'rectangle 2,2 85,28'   # blackout
frame 30 $(icon $s) $(txt 'ARNP' "$ACC")

# 4) tiny marquee scrolling through the text area, then back to ARNP
MSG='  OFFENSIVE SECURITY RESEARCH  //  EST. 2026  //  '
magick -background "$VOID" -font "$FONT" -pointsize 20 +antialias -fill "$ACC" label:"$MSG" "$W/strip.png"
SW=$(magick identify -format '%w' "$W/strip.png")
SH=$(magick identify -format '%h' "$W/strip.png")
# text area is x=29..84 (56px wide), vertically centred
y=$(( (31 - SH) / 2 + 1 ))
for (( x = 0; x <= SW - 56; x += 2 )); do
  frame 4 $(icon $((s + x / 8))) \( "$W/strip.png" -crop 56x${SH}+$x+0 +repage \) -geometry +29+$y -composite
done
s=$((s + SW / 16))

# 5) settle: ARNP fades in via dim -> full
frame 8 $(icon $s) $(txt 'ARNP' "$BRD")
frame 8 $(icon $s) $(txt 'ARNP' "$DIM")
frame 40 $(icon $s) $(txt 'ARNP' "$ACC")

# ---- assemble --------------------------------------------------------------
args=()
for f in "$W"/f*.png; do args+=(-delay "$(cat "$f.delay")" "$f"); done
magick "${args[@]}" -loop 0 -layers optimize "$OUT"
magick identify -format '%n frames, %wx%h\n' "$OUT" | head -1
ls -l "$OUT" | awk '{print $5" bytes"}'
