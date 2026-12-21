#!/usr/bin/env python3
"""Adapt libfprint's egismoc recording to a driver that connects for each action.

The recording of a real 1c7a:0582 sensor has one SDCP handshake at its start. In
emulation mode the host uses fixed keys, so the very same exchange is valid again
later on. This copies it in front of each recorded enroll, verify and identify.
The one verify action is repeated,
to test that prints of other sensors are rejected.

In the recording, the attempt to enroll a known finger ends once the sensor has
recognized it. This driver goes on and enrolls a template of its own, so what follows
is taken from the enrollment of the other finger. It is there several times: the claim to
know the finger is forged, once at the first touch and once at the second, the sensor refuses at the start, it refuses to store the
template, and all goes well. These forgeries and refusals are the only packets which
no sensor has ever sent: how a real one refuses, if it does at all, is not known.

usage: refresh-capture.py IN.pcapng OUT.pcapng
"""
import struct
import sys

LIST = bytes.fromhex("0000000750190400000140")
CONNECT = bytes.fromhex("0000006b505701")
SENSOR_RESET = bytes.fromhex("00000004501a0000")
URB_HEADER = 64
ENROLL_START = bytes.fromhex("00000007501601")
ENROLL_COMMIT = bytes.fromhex("00000027501603")
DELETE = bytes.fromhex("00000027501804")
VERIFY_REPEATS = 4
ALIAS_VERIFY_REPEATS = 3
REFUSED = 0x6a80
OFF_CENTER = 0x6491
RETRY = -1  # stands for a response that was made up, as other negative numbers do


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


def altered(block, payload):
    """The response in this block, but with another payload"""
    packet = 28 + URB_HEADER
    body = bytes.fromhex("5349474500000001") + b"\0\0" + struct.pack(">I", len(payload)) + payload
    check = -sum(struct.unpack(f">{len(body) // 2}H", body)) % 0xffff
    body = body[:8] + struct.pack(">H", check) + body[10:]
    size = packet + len(body) + 4
    header = struct.pack("<II", 6, size) + block[8:20] + struct.pack("<II", *[size - 32] * 2)
    # both lengths of the URB: transferred, and contained in the packet
    urb_header = block[28:28 + 32] + struct.pack("<II", *[len(body)] * 2) + block[28 + 40:packet]
    return header + urb_header + body + struct.pack("<I", size)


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
    _, verify, identify, known, other = starts
    begin, = (i for i in commands if i > other and body[i].startswith(ENROLL_START))
    commit, = (i for i in commands if i > other and body[i].startswith(ENROLL_COMMIT))
    reset, stored = [i for i in commands if i > commit][:2]
    assert body[reset] == SENSOR_RESET and body[stored] == LIST

    def response(command):
        return next(i for i in packets if i > command and
                    urb(all_blocks[i][1])[:2] == ("C", 0x81))

    listing = max(i for i in commands if i < other)
    assert body[listing] == LIST
    touch = list(range(known, listing))
    erase = commands[-2]
    assert body[erase].startswith(DELETE) and body[erase][-32:] == body[commit][-32:]
    replaced = {-i: altered(all_blocks[i][1], struct.pack(">H", REFUSED))
                for i in (response(begin), response(commit))}
    claim = touch[-1]
    identity = bytearray(urb(all_blocks[claim][1])[2][14:])
    assert len(identity) == 32 + 32 + 2
    identity[0] ^= 1
    replaced[RETRY] = altered(all_blocks[claim][1], struct.pack(">H", OFF_CENTER))
    # the second touch is on the same connection, and there is no new list
    retried = [*touch[:-1], -claim][touch.index(next(i for i in commands if i > known)):]
    replaced[-claim] = altered(all_blocks[claim][1], bytes(identity))
    order = [*range(identify), *list(range(verify, identify)) * VERIFY_REPEATS,
             *range(identify, known),
             *touch[:-1], -claim,
             *touch[:-1], RETRY, *retried,
             *touch, *range(begin, response(begin)), -response(begin),
             *touch, *range(begin, response(commit)), -response(commit),
             *touch, *range(begin, stored),
             *list(range(verify, identify)) * ALIAS_VERIFY_REPEATS,
             *range(commands[-3], response(erase) + 1),
             *range(listing, len(all_blocks))]
    stamp = b""
    with open(target, "wb") as out:
        for i in order:
            block = replaced[i] if i < 0 else all_blocks[i][1]
            if block[:4] == b"\6\0\0\0":
                # time must not go backwards
                stamp = max(stamp, block[12:20], key=ticks)
                block = block[:12] + stamp + block[20:]
            if i in starts:
                out.write(b"".join(b[:12] + stamp + b[20:] for b in exchange))
            out.write(block)
    print(f"{sum(i in starts for i in order)} handshakes inserted")


if __name__ == "__main__":
    main(*sys.argv[1:])
