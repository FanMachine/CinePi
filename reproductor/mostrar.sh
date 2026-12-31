#!/bin/bash
set -eu
cd "$(dirname "$0")"
test "$(cat /sys/class/graphics/fb0/virtual_size)" = 1920,1080
test "$(cat /sys/class/graphics/fb0/bits_per_pixel)" = 16
test "$(cat /sys/class/graphics/fb0/stride)" = 3840
test "$(stat -L -c %s pantalla.fb)" = 4147200
test "$(cat /sys/class/tty/tty0/active)" = tty1
! pgrep -x vlc >/dev/null || exit 1
dd if=pantalla.fb of=/dev/fb0 bs=3840 count=1080 status=none
