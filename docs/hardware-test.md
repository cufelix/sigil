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

## Version that enrolls full templates

The same day, after the change that makes the sensor learn a finger even if Windows knows it: `sudo python3 tests/stress.py 50 3` and `tests/suspend.py 3` pass, and there still are 3 templates.

## With a finger

The owner of the laptop has enrolled a finger that Windows knew (one touch, sharing the template of Windows) and reports that it is recognized, but only if it is placed about the same way each time. That is why sigil no longer settles for that template.

Still to be done: enroll a full template on `0584`, next to the one of Windows; reject a wrong finger; really suspend the computer at the lock screen.
