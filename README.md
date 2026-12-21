# sigil: Linux fingerprint driver for Egis / LighTuning 1c7a:0584

**Touch ID style login on Linux for the Egis (LighTuning) `1c7a:0584` fingerprint reader**, as found in the Acer Swift 14. Works with `fprintd`, `sudo` and the lock screen, next to Windows Hello, with a machine-checked protocol core.

```sh
git clone https://github.com/cufelix/sigil && sigil/scripts/install.sh && sigil enroll
```

![Terminal demo: checking the fingerprint sensor, enrolling a finger (simulated), and the proofs](docs/demo.gif)

[Demo as video](docs/demo.mp4)

This sensor does not work with released versions of libfprint. Without Microsoft's Secure Device Connection Protocol (SDCP) it goes through the motions of enrolling a finger and then silently forgets it. sigil is a set of patches for libfprint that makes it work, installed next to your distribution's files instead of over them.

- **Works with what you have.** `fprintd`, GNOME and KDE settings, Linux Mint's Fingwit, `sudo` and the lock screen all use it as is.
- **Checks that the sensor is genuine.** Each time a finger is requested, the sensor has to prove its identity with a certificate chain that ends at Microsoft, and then sign the match with a key that exists for this one request.
- **Learns the whole finger.** Enrolling takes as many touches as the sensor asks for, about 20, and `sigil enroll` tells you where to put the finger for each: middle, sides, tip, edges.
- **Knows your sensor.** A print is bound to the key of the sensor that enrolled it. Another one, even of the same model, is refused.
- **Leaves Windows alone.** Fingers enrolled with Windows Hello live on the same chip. sigil does not delete them. If you enroll a finger that Windows already knows, sigil still has the sensor learn it from scratch, and from then on accepts either template. Deleting the finger here only erases the one that sigil made.
- **Proven where it counts.** See [what is proven, and what is not](#what-is-proven-and-what-is-not).

## Status

| | |
|---|---|
| Tested on real hardware | Acer Swift SF14-51, sensor firmware 9050.2.4.15, Linux Mint 22.2, fprintd 1.94.3 |
| Handshake, authentication of the sensor, cancelling, unplugging | tested on the sensor, [see the log](docs/hardware-test.md) |
| Enrolling full templates, also next to those of Windows | works on the sensor: 7 fingers enrolled, 3 of them known to Windows before |
| Unlocking the screen with a finger | works on the sensor (Cinnamon) |
| Rejecting a wrong finger, waking up from real suspend | **not yet confirmed with a finger**, only by tests |
| Known issue | the sensor once dropped off the USB bus while a finger was being enrolled and came back by itself. The cause is not known. If the sensor is reported as already claimed after that, close the settings window and run `sudo systemctl restart fprintd` |

Other sensors of the family (`0582`, `0586`, `0587`, `05a1`, ...) are handled by the same driver, but I have none of them to test.

## Install

Check that you have the sensor: `lsusb -d 1c7a:0584`

On Ubuntu 24.04, Linux Mint 22 and their relatives:

```sh
git clone https://github.com/cufelix/sigil
sigil/scripts/install.sh      # gets the packages it needs, builds, asks for your password
sigil doctor
```

On other distributions, first install fprintd with its PAM module, git, meson, ninja, a C compiler, PyGObject, and the development files of GUsb, GUdev, OpenSSL, pixman and cairo.

The only things added to your system are `/opt/sigil`, a link in `/usr/local/bin` and a [drop-in](https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html) that tells `fprintd` where to find the library. This build only contains the driver for this family of sensors.

The chip has room for 10 templates, and those of Windows count too.

`scripts/uninstall.sh` removes it all again, except for packages.

## Use

```sh
sigil enroll                      # right index finger, again to replace it
sigil enroll left-index-finger
sigil verify
sigil list
sigil delete left-index-finger
sigil doctor                      # checks everything from the USB port to PAM
```

If a finger is only recognized when you place it just so, run `sigil enroll` again and follow the directions. Should the sensor refuse to learn a finger that Windows knows, sigil falls back to the template of Windows, and says so when it can tell. In that case enroll the finger again in Windows.

Then turn on fingerprint login. **Keep a root shell open while you do this**, so that you can undo it.

- Linux Mint: open *Fingerprints* (Fingwit) and switch it on.
- Others: run `sudo pam-auth-update` and select *Fingerprint authentication*.

Your password keeps working. After a reboot you may still have to type it once: it is what decrypts your keyring or your home directory, and a fingerprint can not do that.

## What is proven, and what is not

"Proven" means that a tool has covered every possible case within the stated bounds, not that many cases were tried.

**The protocol** ([model](proofs/sdcp.pv.in), checked with ProVerif). For an attacker who controls the USB cable, can forge, drop and replay every message, and opens any number of connections and owns the same model of sensor: when the host accepts a finger, the sensor that enrolled it has matched that very template, during that connection, once per acceptance. A second template is only accepted for a finger if the sensor has proven, while that finger was being enrolled, that it matches.

**The parser** ([proofs](proofs/proto.c), checked with CBMC on the [C file](patches/0003-feat-rework-egismoc-for-shared-sensors.patch) that the driver is built from). For every response up to 4096 bytes: no access outside the buffer and no integer overflow. The parts of a handshake cover the message exactly. An error is never mistaken for "no fingers enrolled". The rule that decides about deletion only allows it for templates marked as enrolled by this computer. An enrollment is complete if and only if the sensor has counted every touch it asked for, and bad touches never count. A match is accepted if and only if both the sensor and the template belong to the print.

Both proofs have been shown to be able to fail. The model finds the attack when signature checks are removed, when prints are not bound to their sensor, when connections are reused, or when a second template is taken on trust. Each claim about the parser is also checked for being reachable.

**Not proven:**

- *How well the sensor recognizes fingers.* Matching happens inside the chip, in closed firmware. Its error rates are up to the manufacturer. More touches from more angles should make it recognize you more often, but that is experience and not a theorem. If the sensor mistakes your finger for one that somebody else has enrolled in Windows, then theirs is accepted as well.
- *The rest of the software:* the state machine of the driver, libfprint, OpenSSL, fprintd, PAM and the kernel. These parts are tested, not proven.
- *That the model equals the code.* The model assumes perfect cryptography and honest firmware, and a person wrote it by reading the code.
- *The other operating system.* Whoever has administrator rights in Windows on the same computer controls the sensor too, and could store a finger of theirs under the ID of yours. They could also just change the files of an unencrypted Linux.
- *Enrolling.* The sensor that is connected while you enroll is the one that will be trusted. If somebody swapped it before that, you enroll with theirs.

More in [proofs/README.md](proofs/README.md).

## Check it yourself

```sh
sudo apt install libgirepository1.0-dev gobject-introspection umockdev libumockdev-dev gir1.2-gusb-1.0 valgrind cbmc
scripts/build.sh test
meson test -C .work/build fpi-sdcp egismoc   # unit tests, replay of a real sensor
proofs/run.sh                                # needs cbmc, takes about 8 minutes
proofs/protocol.sh                           # needs ProVerif 2.05
sudo tests/stress.py                         # real sensor, no finger needed
```

In the full test suite of libfprint, `metainfo-validate` can fail: it looks up a link to libfprint's issue tracker, and that server does not always answer it. The file itself is valid (`appstreamcli validate --no-net`), and it is not part of sigil.

Erasing the whole sensor is refused unless `EGISMOC_ALLOW_CLEAR_STORAGE=1` is set for fprintd. Do not run the `custom.py` scripts of libfprint on a sensor that you share with Windows. They erase it.

## How it works

```
 sudo, lock screen ─ PAM ─ fprintd ─ libfprint + sigil ─ USB ─ sensor
                                       │                         │
                                       ├── new key, random ─────▶│
                                       │◀── certificate, signed keys, MAC
                                       ├── "who is this?" ──────▶│ matches the finger
                                       │◀── template ID, MAC ────┤ on the chip
```

The firmware expects the challenge in the last step to be all zeros, so a recorded answer could be replayed for as long as a connection lasts. That is why sigil makes a new connection for each request. It takes about 50 ms.

## Credits and license

The driver is based on work by [Joshua Grisham](https://github.com/joshuagrisham), who reverse engineered these sensors and wrote the original `egismoc` driver and SDCP support, and by Benjamin Berg and the other authors of [libfprint](https://fprint.freedesktop.org/). sigil builds on their unmerged [merge request 547](https://gitlab.freedesktop.org/libfprint/libfprint/-/merge_requests/547).

LGPL 2.1 or later, like libfprint. Not affiliated with Egis, Acer or Microsoft.
