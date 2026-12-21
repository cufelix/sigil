/*
 * Machine-checked proofs about libfprint/drivers/egismoc/egismoc-proto.h.
 *
 * This includes the very file that is compiled into the driver. For CBMC, a
 * nondet_*() value stands for every possible value at once: if it reports success
 * there is no input within the stated bound that violates an assertion or makes the
 * code read or write outside of a buffer. See run.sh for the bounds.
 */
#include <stdlib.h>
#include "egismoc-proto.h"

size_t nondet_size (void);
uint32_t nondet_u32 (void);
_Bool nondet_bool (void);

#define assume(x) __CPROVER_assume (x)
#ifdef VACUITY
/* Every claim has to be reachable, so each of these has to fail; see run.sh */
#define claim(x, text) __CPROVER_assert (0 && (x), text)
#else
#define claim(x, text) __CPROVER_assert (x, text)
#endif

/* A buffer of any length up to max, of exactly that size, with any content */
static uint8_t *
any_buffer (size_t *len, size_t max)
{
  uint8_t *buf;

  *len = nondet_size ();
  assume (*len <= max);
  buf = malloc (*len);
  assume (buf != NULL);
  return buf;
}

/* A buffer about which nothing is known but that its header is consistent */
static uint8_t *
any_response (size_t *len)
{
  uint8_t *buf = any_buffer (len, EGIS_MAX_FRAME);

  assume (egis_response_shape_ok (buf, *len));
  return buf;
}

/* P1: validation is memory safe for all input, and rejects all other sizes */
void
prove_shape (void)
{
  size_t len;
  uint8_t *buf = any_buffer (&len, 2 * EGIS_MAX_FRAME);

  if (egis_response_shape_ok (buf, len))
    {
      claim (len >= EGIS_HEADER + EGIS_STATUS_SIZE && len <= EGIS_MAX_FRAME, "size in range");
      claim (((size_t) buf[12] << 8 | buf[13]) + EGIS_HEADER == len, "length field is exact");
      egis_status (buf, len);
    }
  egis_finger_present (buf, len);
}

/* P2: the summation never overflows (its loop invariant, by induction) */
void
prove_sum_step (void)
{
  size_t i = nondet_size ();
  uint32_t sum = nondet_u32 ();
  uint32_t word = nondet_u32 ();

  assume (i < EGIS_MAX_FRAME && i % 2 == 0 && word <= 0xffff);
  assume (sum <= i / 2 * 0xffff);
  claim (sum <= UINT32_MAX - word, "no overflow");
  claim (sum + word <= (i + 2) / 2 * 0xffff, "invariant is preserved");
}

/* .. and the real function stays in bounds for all frames, of odd length too.
 * Overflow is not checked here, that is what the induction above is for. */
void
prove_sum (void)
{
  size_t len;
  uint8_t *buf = any_buffer (&len, EGIS_MAX_FRAME);

  egis_sum (buf, len);
  claim (1, "always returns");
}

/* P3: the check bytes of a sealed frame are right (the arithmetic, for all sums) */
void
prove_seal_arithmetic (void)
{
  uint32_t rest = nondet_u32 ();
  uint32_t check;

  assume (rest <= EGIS_MAX_FRAME / 2 * 0xffff);
  check = 0xffff - rest % 0xffff;
  claim (check <= 0xffff, "fits into 16 bits");
  claim ((rest + check) % 0xffff == 0, "sum is zero");
}

/* P4: .. and the real code for all short frames: what we send is well formed */
void
prove_seal (void)
{
  uint8_t frame[EGIS_HEADER + 8];
  uint8_t before[EGIS_HEADER + 8];
  size_t n = nondet_size ();
  size_t k = nondet_size ();

  assume (n <= 8 && k < n);
  __CPROVER_havoc_object (frame);
  before[k] = frame[EGIS_HEADER + k];
  egis_seal (frame, n);
  claim (egis_sum (frame, EGIS_HEADER + n) == 0, "check bytes are valid");
  claim (egis_get_be16 (frame + 12) == n && egis_get_be16 (frame + 10) == 0, "length is right");
  claim (frame[EGIS_HEADER + k] == before[k], "payload is untouched");
}

/* P5: any single corrupted 16 bit word is detected, unless 0000 becomes ffff */
void
prove_corruption_detected (void)
{
  uint32_t rest = nondet_u32 ();
  uint32_t good = nondet_u32 ();
  uint32_t bad = nondet_u32 ();

  assume (rest <= (EGIS_MAX_FRAME / 2 - 1) * 0xffff && good <= 0xffff && bad <= 0xffff);
  assume ((rest + good) % 0xffff == 0 && good != bad);
  assume (!(good == 0 && bad == 0xffff) && !(good == 0xffff && bad == 0));
  claim ((rest + bad) % 0xffff != 0, "corruption is detected");
}

/* P6: the parts of a ConnectResponse tile the frame: no gap, no overlap, in bounds */
void
prove_connect (void)
{
  size_t len;
  uint8_t *buf = any_response (&len);
  EgisConnect c;

  if (!egis_parse_connect (buf, len, &c))
    return;

  claim (egis_status (buf, len) == EGIS_STATUS_OK, "only successful responses");
  claim (c.cert_len > 0, "there is a certificate");
  claim (c.random == EGIS_HEADER + 1, "random follows the type");
  claim (c.random + 32 + 2 == c.cert, "certificate follows its length");
  claim (c.cert + c.cert_len == c.device_key, "device key follows");
  claim (c.device_key + 65 == c.firmware_key, "firmware key follows");
  claim (c.firmware_key + 65 == c.firmware_hash, "firmware hash follows");
  claim (c.firmware_hash + 32 == c.model_signature, "model signature follows");
  claim (c.model_signature + 64 == c.device_signature, "device signature follows");
  claim (c.device_signature + 64 == c.mac, "MAC follows");
  claim (c.mac + 32 + EGIS_STATUS_SIZE == len, "nothing is left");
}

/* P7: identities and nonces are in bounds and only come from successful responses */
void
prove_identity_and_nonce (void)
{
  size_t len, mac, id, nonce;
  uint8_t *buf = any_response (&len);

  if (egis_parse_identity (buf, len, &mac, &id))
    {
      claim (egis_status (buf, len) == EGIS_STATUS_OK, "a match needs success");
      claim (mac >= EGIS_HEADER && mac + 32 == id && id + 32 <= len - EGIS_STATUS_SIZE,
             "MAC and ID are disjoint and in bounds");
    }
  if (egis_parse_nonce (buf, len, &nonce))
    claim (nonce >= EGIS_HEADER && nonce + 32 <= len - EGIS_STATUS_SIZE, "nonce is in bounds");
}

/* P8: a list is complete, or it is an error: errors never look like "no prints" */
void
prove_list (void)
{
  size_t len, n;
  uint8_t *buf = any_response (&len);

  if (!egis_parse_list (buf, len, &n))
    return;

  claim (n <= EGIS_MAX_IDS, "count is bounded");
  claim (EGIS_HEADER + n * EGIS_ID_SIZE + EGIS_STATUS_SIZE == len, "IDs tile the frame");
  claim (egis_status (buf, len) == EGIS_STATUS_OK || egis_status (buf, len) == EGIS_STATUS_EMPTY,
         "errors are not lists");
}

/*
 * P9: commands fill their buffer exactly and carry the IDs unmodified. Run once for
 * each number of IDs, up to the capacity of the sensor.
 */
#ifndef N_IDS
#define N_IDS 1
#endif
void
prove_commands (void)
{
  uint8_t ids[N_IDS * EGIS_ID_SIZE];
  uint8_t check[EGIS_CHECK_SIZE (N_IDS)];
  uint8_t erase[EGIS_DELETE_SIZE (N_IDS)];
  size_t k = nondet_size ();

  __CPROVER_havoc_object (ids);
  assume (k < sizeof (ids));

  claim (egis_build_check (check, ids, N_IDS, nondet_bool ()) == sizeof (check), "check size");
  claim (egis_get_be16 (check + 5) + 9 == sizeof (check), "check length field");
  claim (check[7 + 32 + k] == ids[k], "check IDs");

  claim (egis_build_delete (erase, ids, N_IDS) == sizeof (erase), "delete size");
  claim (egis_get_be16 (erase + 5) + 7 == sizeof (erase), "delete length field");
  claim (erase[7 + k] == ids[k], "delete exactly the given IDs");
}

/* P10: a template is erased only if this host has enrolled it */
void
prove_delete_policy (void)
{
  EgisOwner owner = nondet_u32 ();

  claim ((egis_delete_policy (owner) == EGIS_DELETE_ERASE) == (owner == EGIS_OWNER_HOST),
         "erase if and only if it is ours");
}

/*
 * P11: one more touch. Together with the start (nothing done), this is an induction
 * over enrollments of any length: a template is only stored once the sensor has
 * merged as many touches as it asked for, and only good touches count.
 */
void
prove_capture (void)
{
  size_t len;
  uint8_t *buf = any_response (&len);
  EgisProgress before = { nondet_u32 (), nondet_u32 () };
  EgisProgress p = before;
  bool good = egis_status (buf, len) == EGIS_STATUS_OK;
  EgisCapture result;

  assume (before.done < before.total && before.total <= EGIS_MAX_CAPTURES);
  result = egis_capture_next (&p, buf, len);

  if (result == EGIS_CAPTURE_AGAIN)
    claim (p.done == before.done && p.total == before.total, "a bad touch changes nothing");
  else
    {
      claim (good, "only good touches count");
      claim (p.done > before.done, "each one is progress");
      claim (p.total <= EGIS_MAX_CAPTURES, "the end is in reach");
      claim ((result == EGIS_CAPTURE_COMPLETE) == (p.done == p.total),
             "complete if and only if nothing is missing");
    }
  if (result == EGIS_CAPTURE_ADDED)
    claim (p.done < p.total, "the invariant is preserved");
  if (result != EGIS_CAPTURE_AGAIN && len == EGIS_HEADER + 4)
    claim (p.done == buf[14] && p.total == buf[15], "the count is that of the sensor");
}

/* P12: the mark of a print survives being written and read, for all of its values */
void
prove_mark_round_trip (void)
{
  EgisMark in, out;
  char text[EGIS_MARK_MAX];
  size_t k = nondet_size ();
  size_t len;

  __CPROVER_havoc_object (&in);
  in.has_alias = nondet_bool ();
  assume (in.owner == EGIS_OWNER_HOST || (in.owner == EGIS_OWNER_SHARED && !in.has_alias));
  assume (k < 32);

  len = egis_build_mark (text, &in);
  claim (len < sizeof (text) && text[len] == 0, "terminated, within the buffer");
  egis_parse_mark (text, len, &out);
  claim (out.owner == in.owner && out.has_alias == in.has_alias, "same owner");
  claim (out.sensor[k] == in.sensor[k], "same sensor");
  if (in.has_alias)
    claim (out.alias[k] == in.alias[k], "same alias");
}

/* P13: any other text is read safely, and only exact marks have an owner */
void
prove_mark_parse (void)
{
  size_t len;
  char *text = (char *) any_buffer (&len, 2 * EGIS_MARK_MAX);
  EgisMark mark;

  egis_parse_mark (text, len, &mark);
  if (mark.owner != EGIS_OWNER_UNKNOWN)
    {
      char again[EGIS_MARK_MAX];
      size_t k = nondet_size ();

      claim (egis_build_mark (again, &mark) == len, "exact size");
      assume (k < len);
      claim (again[k] == text[k], "each character is what we would have written");
    }
  if (mark.has_alias)
    claim (mark.owner == EGIS_OWNER_HOST && len == 14 + 64 + 1 + 64, "alias only with our own");
  if (mark.owner == EGIS_OWNER_HOST)
    claim (text[8] == 'o' && text[13] == ':', "ours only if it says so");
}

/* P14: a match counts if and only if it is of this sensor and of a template of the print */
void
prove_accepts (void)
{
  EgisMark mark;
  uint8_t id[32], sensor[32], matched[32];
  bool same_id = true, same_alias = true, same_sensor = true;

  __CPROVER_havoc_object (&mark);
  mark.has_alias = nondet_bool ();
  __CPROVER_havoc_object (id);
  __CPROVER_havoc_object (sensor);
  __CPROVER_havoc_object (matched);
  for (int i = 0; i < 32; i++)
    {
      same_id = same_id && matched[i] == id[i];
      same_alias = same_alias && matched[i] == mark.alias[i];
      same_sensor = same_sensor && sensor[i] == mark.sensor[i];
    }

  claim (egis_accepts (&mark, id, sensor, matched) ==
         (mark.owner != EGIS_OWNER_UNKNOWN && same_sensor &&
          (same_id || (mark.has_alias && same_alias))),
         "accepted if and only if sensor and template ID belong to the print");
  if (egis_accepts (&mark, id, sensor, matched))
    claim (mark.owner != EGIS_OWNER_UNKNOWN, "never for a print without a mark");
}
