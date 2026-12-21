# Proofs

## Parser: `run.sh`

[CBMC](https://www.cprover.org/cbmc/) turns C code into a logical formula and searches for an input that breaks a claim. "PROVED" means that no such input exists within the bound. The code under test is `egismoc-proto.h`, the same file that the compiler sees when it builds the driver.

| Proof | Bound | Claim |
|---|---|---|
| `shape` | 0 to 8192 bytes | Validation reads only the buffer, accepts only 16 to 4096 bytes whose length field is exact |
| `sum` | 0 to 4096 bytes | The checksum reads only the buffer |
| `sum_step` | induction | The checksum can not overflow |
| `seal_arithmetic` | all sums | The check bytes make the sum zero |
| `seal` | payloads up to 8 bytes | The same for the real function, and the payload is not altered |
| `corruption_detected` | all sums | A single wrong 16-bit word is always noticed, except for `0000` and `ffff` being swapped, which this checksum can not tell apart |
| `connect` | 16 to 4096 bytes | The parts of the handshake cover the message without gaps or overlaps |
| `identity_and_nonce` | 16 to 4096 bytes | MAC, ID and nonce are in bounds, and only taken from successful responses |
| `list` | 16 to 4096 bytes | An accepted list is complete and has at most 10 IDs. Errors are not lists |
| `commands` | 1 to 10 IDs, the capacity of the sensor | Commands fill their buffer exactly and contain exactly the given IDs |
| `delete_policy` | all values | The rule for deletion says "erase" if and only if the owner is this computer. Who the owner is comes from the mark that the driver stores with each print, see below |
| `capture` | one touch, any response, up to 64 touches in total; induction over the enrollment | Only good touches count, each adds to the count, and the enrollment is complete if and only if the sensor has counted all the touches it asked for |
| `mark_round_trip` | all marks | Owner, sensor and second template of a print are read back exactly as written |
| `mark_parse` | 0 to 288 bytes | Any other text is read safely. Text only has an owner if it is, character by character, what the driver would have written |
| `accepts` | all values | A match is accepted if and only if the print has an owner, the sensor is the one that enrolled it, and the template is that of the print or its recorded second one |

All proofs except `sum` also check for signed and unsigned overflow, lossy conversions, invalid shifts and division by zero.

Each proof then runs again with all claims replaced by *false*. All of them have to fail. Otherwise a claim would only hold because the code never gets there.

The proofs cover this file, not its callers. That `egismoc.c` validates each response before using it is visible in one place, `egismoc_cmd_receive_cb()`.

## Protocol: `protocol.sh`

[ProVerif](https://proverif.inria.fr/) reasons about any number of sessions, with an attacker who controls all communication and owns genuine sensors of the same model. Cryptography is treated as perfect.

| Variant | Match is genuine and fresh (Q1) | Match is genuine (Q2) | Host never accepts (Q3) | Only recorded templates unlock a print (Q4) | Second templates never unlock (Q5) |
|---|---|---|---|---|---|
| this driver | true | true | false | true | false |
| claim signatures not verified | **false** | **false** | false | **false** | false |
| prints not bound to a sensor | **false** | **false** | false | **false** | false |
| connection reused | **false** | true | false | true | false |
| second template not verified | true | true | false | **false** | false |

Q3 and Q5 have to be false, or else the others would be true for no reason.

A finger may have two templates on the sensor: the one enrolled here, and one that Windows had made of it before. Q4 says that when a finger unlocks a print, the sensor has just matched the template enrolled for that print, or else one that it had also matched at the time of enrolling.

Outside of the model: which sensor is there when enrolling (the first contact is trusted), whether all touches of an enrollment come from the same finger, another operating system on the same computer (see the main README), compromised sensor firmware, leaked vendor keys, the certificate chain above the model certificate (merged into a single CA), and side channels.

The recorded output is in [`result.txt`](result.txt) and [`protocol-result.txt`](protocol-result.txt).
