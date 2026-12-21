# Test on the real sensor

21 December 2026, Acer Swift SF14-51, `1c7a:0584`, firmware 9050.2.4.15, Linux 7.0.0, Linux Mint 22.2, fprintd 1.94.3, OpenSSL 3.0.13. Nobody touched the sensor during these tests.

`sudo tests/stress.py 100 2`:

```
100 times opened and authenticated, slowest 312 ms
200 enrollments cancelled at random moments, slowest 49 ms
10 clients killed in the middle of an enrollment, sensor usable after each
PASS: fprintd is still the same process
```

`tests/suspend.py 5` tells the driver to suspend while it waits for a finger. The computer itself was not suspended:

```
suspended in 1 ms (Cannot run while suspended.), 3 templates after resuming   (5 times)
PASS
```

Also:

- The USB device was disabled during an enrollment and enabled again, 3 times. The client got an error each time, fprintd kept running and the sensor worked again.
- Uninstalling went back to the libfprint of the distribution, and installing again worked.
- The list of templates on the sensor (3, enrolled by another operating system) was the same before and after all of this.

Still to be done, as it takes a finger: enroll, match, reject a wrong finger, and really suspend the computer at the lock screen.
