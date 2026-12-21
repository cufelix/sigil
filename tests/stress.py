#!/usr/bin/python3
"""Cancel real actions on the real sensor at random moments. Needs no finger.

Nothing is stored or deleted on the sensor: each enrollment is stopped while it
waits for a finger, so keep your hands off. usage: sudo stress.py [rounds] [seed]
"""
import importlib.machinery
import importlib.util
import os
import random
import subprocess
import sys
import time

from gi.repository import GLib

here = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("sigil", here + "/../bin/sigil")
sys.dont_write_bytecode = True
sigil = importlib.util.module_from_spec(importlib.util.spec_from_loader("sigil", loader))
loader.exec_module(sigil)


def daemon():
    return subprocess.run(["systemctl", "show", "-P", "MainPID", "fprintd"],
                          capture_output=True, text=True).stdout.strip()


def cancelled_enroll(sensor, delay):
    sensor.call("EnrollStart", GLib.Variant("(s)", ("right-index-finger",)))
    time.sleep(delay)
    begin = time.monotonic()
    sensor.call("EnrollStop")
    return time.monotonic() - begin


def main(rounds=100, seed=1):
    rng = random.Random(seed)
    if len(sys.argv) > 3:  # child which gets killed
        with sigil.Sensor("") as sensor:
            sensor.call("EnrollStart", GLib.Variant("(s)", ("right-index-finger",)))
            print("started", flush=True)
            time.sleep(60)
    sigil.Sensor("").property("name")
    pid = daemon()
    opened, stopped = [], []
    for _ in range(rounds):
        begin = time.monotonic()
        with sigil.Sensor("") as sensor:
            opened.append(time.monotonic() - begin)
            for _ in range(2):
                stopped.append(cancelled_enroll(sensor, rng.uniform(0, 0.25)))
    print(f"{rounds} times opened and authenticated, slowest {max(opened) * 1000:.0f} ms")
    print(f"{len(stopped)} enrollments cancelled at random moments, "
          f"slowest {max(stopped) * 1000:.0f} ms")

    kills = max(rounds // 10, 1)
    for _ in range(kills):
        child = subprocess.Popen([sys.executable, __file__, "1", "1", "child"],
                                 stdout=subprocess.PIPE)
        child.stdout.readline()
        time.sleep(rng.uniform(0, 0.25))
        child.kill()
        child.wait()
        for _ in range(50):  # fprintd needs a moment to notice
            try:
                with sigil.Sensor(""):
                    break
            except sigil.Failure:
                time.sleep(0.1)
        else:
            sys.exit("FAIL: sensor is stuck after its client was killed")
    print(f"{kills} clients killed in the middle of an enrollment, sensor usable after each")
    if daemon() != pid:
        sys.exit("FAIL: fprintd crashed or was restarted")
    print("PASS: fprintd is still the same process")


if __name__ == "__main__":
    main(*map(int, sys.argv[1:3]))
