#!/bin/sh
# Check the protocol model. Needs ProVerif 2.05, usage: PROVERIF=path protocol.sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT

check() { # title, expected results of Q1 Q2 Q3, cpp flags
    title=$1; want=$2; shift 2
    cpp -P -traditional-cpp "$@" sdcp.pv.in "$tmp/m.pv"
    got=$("${PROVERIF:-proverif}" "$tmp/m.pv" | grep '^RESULT' |
          grep -v '^RESULT (' | sed -E 's/.* (is|be) (true|false|proved).*/\2/' | tr '\n' ' ')
    [ "$got" = "$want " ] || { echo "$title: Q1 Q2 Q3 = $got, expected $want"; exit 1; }
    case $want in
        "true true false") verdict="PROVED  every match is genuine and fresh" ;;
        "false true false") verdict="BROKEN  old answers can be replayed (expected)" ;;
        *) verdict="BROKEN  a match can be faked (expected)" ;;
    esac
    printf '%-31s %s\n' "$title" "$verdict"
}

check "this driver"                    "true true false"
check "claim signatures not verified"  "false false false" -DNO_SIGNATURES
check "prints not bound to a sensor"  "false false false" -DNO_PINNING
check "connection reused"              "false true false"  -DREUSE_SESSION
