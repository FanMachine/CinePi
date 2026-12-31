#!/bin/sh
set -eu
cd "$(dirname "$0")"
inc=${INCLUDE_DIR:-/usr/include}
mkdir -p plugins
gcc -DRENDER -O3 -I"$inc/cairo" ficha.c -l:libcairo.so.2 -lm -o render
gcc -shared -fPIC -O3 -Wall -D__PLUGIN__ -DMODULE_STRING='"ficha"' -DMODULE_NAME=ficha \
    -I"$inc/vlc/plugins" -I"$inc/cairo" ficha.c -l:libvlccore.so.9 -l:libcairo.so.2 -lm -o plugins/libficha_plugin.so
VLC_PLUGIN_PATH="$PWD/plugins" cvlc --ignore-config --list 2>&1 | grep -E '^[[:space:]]+ficha[[:space:]]'
