#!/bin/sh
# Run all proofs. usage: run.sh [directory with egismoc-proto.h]
set -eu
cd "$(dirname "$0")"
inc=${1:-../.work/libfprint/libfprint/drivers/egismoc}
memory="--bounds-check --pointer-check --pointer-overflow-check --unwinding-assertions"
flags="$memory --signed-overflow-check
 --unsigned-overflow-check --div-by-zero-check --conversion-check --undefined-shift-check"

# Each proof runs twice. The second run replaces all claims by "false": if one of
# them still holds then it can not be reached, and has only been proven vacuously.
prove() {
    name=$1; unwind=$2; entry=prove_$name; checks=${3:-$flags}
    define=${4:-}
    printf '%-24s' "$name${define#-DN_IDS=}"
    if ! out=$(cbmc proto.c $define -I "$inc" --function "$entry" --unwind "$unwind" $checks 2>&1); then
        echo FAILED; echo "$out" | grep -E 'FAILURE|error'; exit 1
    fi
    out=$(cbmc proto.c -DVACUITY $define -I "$inc" --function "$entry" --unwind "$unwind" 2>&1 || true)
    total=$(echo "$out" | grep -c "^\[$entry\.assertion") || true
    reached=$(echo "$out" | grep -c "^\[$entry\.assertion.*FAILURE") || true
    if [ "$total" = 0 ] || [ "$total" != "$reached" ]; then
        echo "VACUOUS ($reached of $total claims reachable)"; exit 1
    fi
    echo "PROVED  $total claims, all reachable"
}

prove shape 9
prove sum 2049 "$memory"
prove sum_step 1
prove seal_arithmetic 1
prove seal 12
prove corruption_detected 1
prove connect 9
prove identity_and_nonce 9
prove list 9
for n in 1 2 3 4 5 6 7 8 9 10; do
    prove commands 321 "$flags" "-DN_IDS=$n"
done
prove delete_policy 1
prove capture 9
prove mark_round_trip 66
prove mark_parse 66
prove accepts 33
