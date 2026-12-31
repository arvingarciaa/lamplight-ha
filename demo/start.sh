#!/usr/bin/env bash
# Puts the repo's files into a demo Home Assistant config folder.
# usage: demo/start.sh [folder] [--run]     (--run also starts "hass", when it is installed)
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
dir="${1:-$repo/demo/run}"
mkdir -p "$dir/www/community" "$dir/packages" "$dir/themes" "$dir/lamplight"
python3 "$repo/dashboards/lamplight.py"
cp -r "$repo/demo/config/." "$dir/"
cp -r "$repo/www/lamplight" "$dir/www/"
cp "$repo"/packages/lamplight_{helpers,scripts,templates,automations_core}.yaml "$dir/packages/"
cp "$repo"/themes/*.yaml "$repo/dashboards/out/lamplight.yaml" "$dir/themes/"
cp "$repo"/dashboards/out/ll-*.json "$dir/lamplight/"
cp "$repo/dashboards/resources.yaml" "$dir/lamplight/resources.yaml"
sed -n '/^  /s/^  //p' "$repo/dashboards/out/lovelace.yaml" > "$dir/lamplight/dashboards.yaml"

gh="https://github.com" raw="https://raw.githubusercontent.com"
get() { [ -s "$dir/www/community/$1" ] || curl -fsSL -o "$dir/www/community/$1" "$2" || echo "Download failed: $2" >&2; }
get button-card.js "$gh/custom-cards/button-card/releases/download/v7.1.1/button-card.js" &
get card-mod.js "$raw/thomasloven/lovelace-card-mod/v4.2.1/card-mod.js" &
get layout-card.js "$raw/thomasloven/lovelace-layout-card/v2.4.7/layout-card.js" &
get mini-graph-card-bundle.js "$gh/kalkih/mini-graph-card/releases/download/v0.14.1/mini-graph-card-bundle.js" &
get kiosk-mode.js "$gh/NemesisRE/kiosk-mode/releases/download/v16.1.0/kiosk-mode.js" &
wait
for card in button-card card-mod layout-card mini-graph-card-bundle kiosk-mode; do
  [ -s "$dir/www/community/$card.js" ] || { echo "Not ready: $card.js is missing. Check your internet connection and run this again." >&2; exit 1; }
done
echo "Demo ready in $dir"
if [ "${2:-}" = "--run" ]; then exec hass -c "$dir"; fi
