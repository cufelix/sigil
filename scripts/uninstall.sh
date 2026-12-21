#!/bin/sh
# Go back to the libfprint of the distribution. Enrolled fingers are kept: delete
# them first ("sigil delete") if you want the templates gone from the sensor.
set -eu
sudo rm -f /etc/systemd/system/fprintd.service.d/sigil.conf /usr/local/bin/sigil
sudo rmdir --ignore-fail-on-non-empty /etc/systemd/system/fprintd.service.d 2>/dev/null || true
sudo rm -rf /opt/sigil
sudo systemctl daemon-reload
sudo systemctl stop fprintd.service
echo "Removed."
