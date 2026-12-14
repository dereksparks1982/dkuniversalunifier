#!/bin/sh
set -eu
cd "$(dirname "$0")"
sudo install -o root -g root -m 0644 70-dk-unifier.rules /etc/udev/rules.d/70-dk-unifier.rules
sudo udevadm control --reload-rules
sudo udevadm trigger --subsystem-match=hidraw
sudo udevadm settle
printf '%s\n' 'Receiver access configured. Reconnect the receiver, then retry as your normal user.'
