#!/bin/bash
set -eu
export PULSE_RUNTIME_PATH="$XDG_RUNTIME_DIR/sonido"
mkdir -p -m700 "$PULSE_RUNTIME_PATH"
exec /usr/bin/pulseaudio -n --daemonize=no --use-pid-file=no --exit-idle-time=-1 --disable-shm=yes --log-target=stderr --realtime=no --high-priority=no \
 -L 'module-alsa-sink device=hdmi:CARD=vc4hdmi,DEV=0 sink_name=cinepi rate=48000 channels=2 format=s16le tsched=0 fragments=4 fragment_size=2400' \
 -L "module-native-protocol-unix socket=$PULSE_RUNTIME_PATH/native auth-anonymous=1"
