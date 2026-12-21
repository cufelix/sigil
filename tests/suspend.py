#!/usr/bin/python3
"""Suspend and resume the driver while it waits for a finger. Needs no finger.

The computer is not suspended, only the driver is told so. fprintd must not run.
usage: sudo env LD_LIBRARY_PATH=.work/build/libfprint \
    GI_TYPELIB_PATH=.work/build/libfprint tests/suspend.py [rounds]
"""
import os
import sys
import time

os.environ["FP_DRIVERS_ALLOWLIST"] = "egismoc"
for variable in ("EGISMOC_ALLOW_CLEAR_STORAGE", "FP_DEVICE_EMULATION"):
    os.environ.pop(variable, None)

import gi
gi.require_version("FPrint", "2.0")
from gi.repository import FPrint, GLib

loop = GLib.MainContext.default()
context = FPrint.Context()  # has to outlive the device
device, = context.get_devices()
device.open_sync()
before = device.list_prints_sync()

for _ in range(int(sys.argv[1]) if len(sys.argv) > 1 else 5):
    outcome = []

    def done(dev, result):
        try:
            outcome.append(dev.enroll_finish(result))
        except GLib.Error as error:
            outcome.append(error)

    device.enroll(FPrint.Print.new(device), None, None, None, done)
    end = time.monotonic() + 1
    while time.monotonic() < end:
        loop.iteration(False)
        time.sleep(0.005)
    assert not outcome, f"enroll ended early: {outcome}"
    assert device.get_finger_status() & FPrint.FingerStatusFlags.NEEDED

    begin = time.monotonic()
    try:
        device.suspend_sync()
    except GLib.Error as error:
        assert error.matches(FPrint.DeviceError.quark(), FPrint.DeviceError.NOT_SUPPORTED), error
    took = time.monotonic() - begin
    while not outcome:
        loop.iteration(True)
    assert isinstance(outcome[0], GLib.Error), outcome
    assert took < 1, took
    try:
        device.resume_sync()
    except GLib.Error as error:
        assert error.matches(FPrint.DeviceError.quark(), FPrint.DeviceError.NOT_SUPPORTED), error
    after = device.list_prints_sync()
    assert len(after) == len(before) and all(a.equal(b) for a, b in zip(after, before))
    print(f"suspended in {took * 1000:.0f} ms ({outcome[0].message}), "
          f"{len(after)} templates after resuming")

device.close_sync()
print("PASS")
