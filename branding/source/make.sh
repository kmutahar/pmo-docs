#!/usr/bin/env bash
# Rebuilds ../logo, ../web and ../board. Needs Python 3.10+, Google Chrome (or another renderer
# render_png.py supports) and, on the first run only, network access to install fonttools and brotli.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd); out=$(dirname "$src")
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
[ -x "$src/.venv/bin/python" ] || { python3 -m venv "$src/.venv"; "$src/.venv/bin/pip" install -q fonttools brotli; }
cd "$work"
"$src/.venv/bin/python" -B "$src/build.py" "$src/font/ibm-plex-sans-latin-wght-normal.woff2"
png() { python3 -B "$src/render/render_png.py" "$1" -o "$2" "${@:3}"; }
for n in 16 32 48; do png favicon.svg favicon-$n.png --size $n; done
python3 -B "$src/render/render_png.py" favicon.svg --ico favicon.ico --ico-sizes 16 32 48
png app-icon-square.svg apple-touch-icon.png --size 180
png app-icon.svg icon-192.png --size 192
png app-icon.svg icon-512.png --size 512
png app-icon-maskable.svg maskable-512.png --size 512
png horizontal-color.svg horizontal-color.png --width 1600 --height 372
png horizontal-on-dark.svg horizontal-on-dark.png --width 1600 --height 372
python3 -B "$src/render/presentation_board.py" board.json -o board.html --png-dir slides
mkdir -p "$out/logo" "$out/web" "$out/board"
cp {symbol,horizontal,stacked}-*.svg horizontal-*.png "$out/logo/"
cp favicon.svg favicon.ico favicon-*.png app-icon*.svg apple-touch-icon.png icon-*.png maskable-*.png site.webmanifest head-snippet.html "$out/web/"
cp board.html slides/*.png "$out/board/"
echo "built into $out"
