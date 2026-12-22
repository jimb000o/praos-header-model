#!/bin/sh
# One command: fetch the pinned test data, check every hash, run the self-tests and the model.
# Needs: python3 (3.10 or later) with the `cryptography` package, curl, sha256sum.
set -eu
cd "$(dirname "$0")"

mkdir -p cache out
repo=""
while read -r first second third rest; do
  case "$first" in
    "#")
      if [ "$second" = "source" ]; then repo="$third $rest"; fi
      continue ;;
    "") continue ;;
  esac
  name=$second
  path=$third
  base="https://raw.githubusercontent.com/${repo%% *}/$(echo "$repo" | cut -d' ' -f2)"
  if [ ! -f "cache/$name" ]; then
    curl -fsSL -o "cache/$name" "$base/$path"
  fi
  echo "$first  cache/$name" | sha256sum -c - >/dev/null || { echo "HASH MISMATCH: $name"; exit 1; }
done < data-sources.txt
echo "Test data: $(grep -c -v -e '^#' -e '^$' data-sources.txt) files, every SHA-256 as pinned"

CASES=cache/header-test-cases.json
python3 -m praos_model.selftest "$CASES"
python3 -m praos_model.run_cases "$CASES" out > out/summary.json
python3 -m praos_model.real_headers cache out > out/real-headers-summary.json
python3 -m praos_model.thresholds cache/leader-thresholds.tsv out > out/thresholds-summary.json
python3 - <<'PY'
import json
s = json.load(open("out/summary.json"))
o = s["order of the expected reasons"]
print("Cases:", s["facts"]["cases"], "| verdicts:", s["tally"],
      "| with the node's arithmetic:", s["tally with the node's arithmetic in check 7"])
print("Order of reasons: of", o["cases with an expected reason"], "failing cases,",
      o["vrf-first"]["cases whose expected reason is the first failure"], "fit 'VRF checks first',",
      o["node"]["cases whose expected reason is the first failure"], "fit the node's order")
h = json.load(open("out/real-headers-summary.json"))
fit = h["checks 1 to 3 pass with SlotsPerKESPeriod (file names)"]
print("Real headers: checks 1 to 3 pass on", len(fit["129600"]), "with the public networks' KES period (129600 slots)",
      "|", len(fit["86400"]), "more fit only 86400, network unknown: signature layout confirmed",
      "| evolutions", h["those evolutions, sorted"][0], "to", h["those evolutions, sorted"][-1])
t = json.load(open("out/thresholds-summary.json"))
print("Threshold rows:", t["rows"], "| node arithmetic agrees:", t["node mode agrees with the file"],
      "| exact arithmetic agrees:", t["exact mode agrees with the file"])
print("Details: out/table.md, out/real-headers.md, out/thresholds.md and the .json files beside them")
PY
