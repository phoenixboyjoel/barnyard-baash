#!/usr/bin/env bash
# Builds the browser version and uploads it to itch.io.
#   tools/web_push.sh ITCH_USER/GAME_SLUG
# Needs butler (Q:\PFS\tools\butler) logged in (`butler login`, once).
# The first upload of a page needs two clicks on itch.io: Kind of project =
# HTML, and "This file will be played in the browser" on the upload.
set -e
TARGET="$1"
if [ -z "$TARGET" ]; then
  echo "usage: tools/web_push.sh ITCH_USER/GAME_SLUG"
  exit 1
fi
G="${GODOT:-/c/Users/phoen/Downloads/Godot_v4.6.2-stable_win64.exe/Godot_v4.6.2-stable_win64_console.exe}"
BUTLER="${BUTLER:-/q/PFS/tools/butler/butler.exe}"
cd "$(dirname "$0")/.."
VERSION=$(grep -o 'config/version="[^"]*"' project.godot | cut -d'"' -f2)
mkdir -p builds/web
timeout 600 "$G" --headless --path . --export-release "Web" builds/web/index.html
"$BUTLER" push builds/web "$TARGET:html5" --userversion "$VERSION"
