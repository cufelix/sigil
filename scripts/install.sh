#!/bin/sh
# Make fprintd use this driver. Nothing that belongs to the distribution is changed:
# the library goes to /opt/sigil, and a drop-in tells fprintd to load it from there.
set -eu
cd "$(dirname "$0")/.."

# On Debian, Ubuntu, Mint and relatives, get what the build needs
if command -v apt-get >/dev/null; then
    missing=
    for package in fprintd libpam-fprintd git meson ninja-build gcc pkg-config libglib2.0-dev-bin \
        libgusb-dev libgudev-1.0-dev libssl-dev libpixman-1-dev libcairo2-dev python3-gi; do
        dpkg-query -W -f '${Status}' "$package" 2>/dev/null | grep -q "ok installed" ||
            missing="$missing $package"
    done
    # shellcheck disable=SC2086
    [ -z "$missing" ] || { sudo apt-get update; sudo apt-get install -y $missing; }
fi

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
