#!/bin/sh
# Fetch the pinned libfprint, apply the patches and build it into .work/release, or
# together with everything that the tests need into .work/build: build.sh [test]
set -eu
cd "$(dirname "$0")/.."
commit=2d7c5277de08c6b29b3fac7447f17a516fbc4d1c
prefix=/opt/sigil

for tool in git meson ninja cc pkg-config glib-compile-resources; do
    command -v "$tool" >/dev/null || { echo "missing: $tool (see README)" >&2; exit 1; }
done

sum=$(cat patches/*.patch | sha256sum)
if [ -d .work/libfprint ] && [ "$(cat .work/patches.sha256 2>/dev/null)" != "$sum" ]; then
    echo "The patches have changed. Delete .work and run this again." >&2
    exit 1
fi

if [ ! -d .work/libfprint ]; then
    rm -rf .work/fetch
    mkdir -p .work
    git init -q .work/fetch
    git -C .work/fetch fetch -q --depth 1 \
        https://gitlab.freedesktop.org/libfprint/libfprint.git "$commit"
    git -C .work/fetch checkout -q "$commit"
    git -C .work/fetch -c user.name=sigil -c user.email=sigil@localhost am -q "$PWD"/patches/*.patch
    echo "$sum" > .work/patches.sha256
    mv .work/fetch .work/libfprint
fi

# What gets installed has just this driver, the other build has those for testing too
build() {
    [ -d "$1" ] || meson setup "$1" .work/libfprint \
        --prefix="$prefix" --libdir=lib --buildtype=debugoptimized -Ddrivers="$2" \
        -Ddoc=false -Dgtk-examples=false -Dinstalled-tests=false -Dintrospection="$3" \
        -Dudev_rules=disabled -Dudev_hwdb=disabled
    ninja -C "$1"
}

if [ "${1:-}" = test ]; then
    build .work/build egismoc,virtual_image,virtual_device,virtual_device_storage,virtual_sdcp true
else
    build .work/release egismoc false
fi
