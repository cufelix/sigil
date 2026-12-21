#!/bin/sh
# Check the protocol model. Needs ProVerif 2.05, usage: PROVERIF=path protocol.sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT

check() { # title, expected results of Q1 to Q5, cpp flags
    title=$1; want=$2; shift 2
    cpp -P -traditional-cpp "$@" sdcp.pv.in "$tmp/m.pv"
    got=$("${PROVERIF:-proverif}" "$tmp/m.pv" | grep '^RESULT' |
          grep -v '^RESULT (' | sed -E 's/.* (is|be) (true|false|proved).*/\2/' | tr '\n' ' ')
    [ "$got" = "$want " ] || { echo "$title: Q1 to Q5 = $got, expected $want"; exit 1; }
    case $want in
        "true true false true false") verdict="PROVED  only enrolled templates unlock" ;;
        "false true false true false") verdict="BROKEN  old answers can be replayed (expected)" ;;
        "true true false false false") verdict="BROKEN  other fingers can unlock (expected)" ;;
        *) verdict="BROKEN  a match can be faked (expected)" ;;
    esac
    printf '%-31s %s\n' "$title" "$verdict"
}

check "this driver"                    "true true false true false"
check "claim signatures not verified"  "false false false false false" -DNO_SIGNATURES
check "prints not bound to a sensor"  "false false false false false" -DNO_PINNING
check "connection reused"              "false true false true false" -DREUSE_SESSION
check "second template not verified" "true true false false false" -DNO_ALIAS_PROOF
