#!/usr/bin/env python3
"""Adapt libfprint's egismoc recording to a driver that connects for each action.

The recording of a real 1c7a:0582 sensor has one SDCP handshake at its start. In
emulation mode the host uses fixed keys, so the very same exchange is valid again
later on. This copies it in front of each recorded enroll, verify and identify.
The one verify action is repeated,
to test that prints of other sensors are rejected. No other packet is touched.

usage: refresh-capture.py IN.pcapng OUT.pcapng
"""
import struct
import sys

LIST = bytes.fromhex("0000000750190400000140")
CONNECT = bytes.fromhex("0000006b505701")
SENSOR_RESET = bytes.fromhex("00000004501a0000")
URB_HEADER = 64
VERIFY_REPEATS = 4


def blocks(data):
    pos = 0
    while pos < len(data):
        kind, size = struct.unpack_from("<II", data, pos)
        yield kind, data[pos:pos + size]
        pos += size


def urb(block):
    """(type, endpoint, payload) of an enhanced packet block"""
    packet = block[28:28 + struct.unpack_from("<I", block, 20)[0]]
    return chr(packet[8]), packet[10], packet[URB_HEADER:]


def ticks(stamp):
    high, low = struct.unpack("<II", stamp) if stamp else (0, 0)
    return high << 32 | low


def main(source, target):
    all_blocks = list(blocks(open(source, "rb").read()))
    packets = [i for i, (kind, _) in enumerate(all_blocks) if kind == 6]
    commands = [i for i in packets
                if urb(all_blocks[i][1])[:2] == ("S", 0x02)]
    body = {i: urb(all_blocks[i][1])[2][10:] for i in commands}

    connect = [i for i in commands if body[i].startswith(CONNECT)]
    assert len(connect) == 1, "expected exactly one handshake"
    exchange = [all_blocks[i][1] for i in packets if i >= connect[0]][:4]
    assert [urb(b)[:2] for b in exchange] == [("S", 2), ("C", 2), ("S", 0x81), ("C", 0x81)]

    # an action which needs a session is a list command followed by a reset
    starts = [i for i, following in zip(commands, commands[1:])
              if body[i] == LIST and body[following] == SENSOR_RESET]
    _, verify, identify, *_ = starts
    order = [*range(identify), *list(range(verify, identify)) * VERIFY_REPEATS,
             *range(identify, len(all_blocks))]
    stamp = b""
    with open(target, "wb") as out:
        for i in order:
            block = all_blocks[i][1]
            if all_blocks[i][0] == 6:
                # time must not go backwards
                stamp = max(stamp, block[12:20], key=ticks)
                block = block[:12] + stamp + block[20:]
            if i in starts:
                out.write(b"".join(b[:12] + stamp + b[20:] for b in exchange))
            out.write(block)
    print(f"{sum(i in starts for i in order)} handshakes inserted")


if __name__ == "__main__":
    main(*sys.argv[1:])
