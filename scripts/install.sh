#!/bin/sh
# Make fprintd use this driver. Nothing that belongs to the distribution is changed:
# the library goes to /opt/sigil, and a drop-in tells fprintd to load it from there.
set -eu
cd "$(dirname "$0")/.."
scripts/build.sh

lib=.work/release/libfprint/libfprint-2.so.2.0.0
dropin=/etc/systemd/system/fprintd.service.d/sigil.conf
[ -f "$lib" ] || { echo "library was not built" >&2; exit 1; }

sudo install -d -o root -g root -m 755 /opt/sigil /opt/sigil/lib /opt/sigil/bin "${dropin%/*}"
# rename over the old one, as fprintd may have it mapped
sudo install -o root -g root -m 644 "$lib" /opt/sigil/lib/.new
sudo mv /opt/sigil/lib/.new /opt/sigil/lib/libfprint-2.so.2
sudo install -o root -g root -m 755 bin/sigil /opt/sigil/bin/sigil
sudo ln -sf /opt/sigil/bin/sigil /usr/local/bin/sigil
printf '[Service]\nEnvironment=LD_LIBRARY_PATH=/opt/sigil/lib\n' | sudo tee "$dropin" >/dev/null
sudo systemctl daemon-reload
sudo systemctl stop fprintd.service # starts again on demand
echo "Installed. Try: sigil doctor"
