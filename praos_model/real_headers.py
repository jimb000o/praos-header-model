"""Real block headers: checks 1 to 3 at KES evolutions above 0.

Usage: python3 -m praos_model.real_headers <cache directory> <output directory>

The 107 cases of `run_cases.py` only have evolution 0. The keys of these 20 headers
have evolved. 16 of them fit the KES period of the public networks (129,600 slots). Four fit
only another period, and their files do not name a network.

What can be checked without the state of the chain:
- check 2: the cold key signed the 48 bytes of the certificate;
- check 3: the body signature verifies. The model tries every evolution 0 to 63 and
  records which ones verify. A correct layout verifies at exactly one;
- checks 1 and 3 together: that one evolution equals `slot div SlotsPerKESPeriod - c0`
  and lies inside the window. This needs the constant of the network, which the files
  do not carry. Two values are tried, see CANDIDATES below.

Two things beyond checks 1 to 3, because they also need no state:
- the VRF output in the header is the hash of the point Gamma in the proof (the second
  half of check 6; the first half needs the epoch nonce);
- the leader value divided by 2^256 is below f. Any pool that may lead has
  p < 1 - (1 - f)^s <= f, so on a network with f = 1/20 every real header must be
  below 0.05.

What cannot be checked here: checks 4 to 8 in full. They need the stake distribution,
the epoch nonce and the issue numbers at each header's point of the chain.
"""
import collections
import hashlib
import json
import sys
from fractions import Fraction

from . import cbor, checks, ed25519_math as ed, kes, run_cases, vrf03

# name -> (kind, where it comes from)
AMARU = "pragma-org/amaru at ac0fb25"
PALLAS = "txpipe/pallas at ec60e79"
FILES = (
    [(f"preprod_{n}.cbor", "header", AMARU)
     for n in (69638382, 70070331, 70070379, 70070426, 70070464)]
    + [("mainnet_blockheader_10817298.cbor", "header", AMARU)]
    + [(f"babbage{i}.block", "block-hex", PALLAS) for i in range(1, 11)]
    + [(f"conway{i}.block", "block-hex", PALLAS) for i in range(1, 5)]
)

# SlotsPerKESPeriod. 129,600 is the value in the Shelley genesis files of mainnet,
# preprod and preview (input-output-hk/cardano-playground at 6440030,
# docs/environments/<network>/shelley-genesis.json). 86,400 is in none of the three;
# it is tried because four files fit it and do not fit 129,600.
CANDIDATES = (129600, 86400)
MAX_KES_EVO = 62           # same three genesis files, `maxKESEvolutions`
ACTIVE_SLOT_COEFF = Fraction(1, 20)   # same three genesis files, `activeSlotsCoeff`


def header_bytes(raw, kind):
    """Returns (header bytes, era tag or None)."""
    if kind == "header":
        return raw, None
    data = bytes.fromhex(raw.decode("ascii").strip())
    # A stored block is [era, [header, transaction bodies, ...]]. Only the three leading
    # bytes are read by hand; the block body holds CBOR that this reader does not support.
    if data[0] != 0x82:
        raise ValueError("not a two-element array")
    era = cbor.decode_item(data, 1)
    if era.kind != "uint" or era.end != 2:
        raise ValueError("no one-byte era tag")
    if data[2] not in (0x84, 0x85):
        raise ValueError("the block is not an array of 4 or 5 elements")
    item = cbor.decode_item(data, 3)
    return data[item.start:item.end], era.value


def proof_to_hash(proof):
    gamma = ed.decode(proof[:32])
    if gamma is None:
        return None
    return hashlib.sha512(vrf03.SUITE + b"\x03" + ed.encode(ed.mul(8, gamma))).digest()


def examine(name, kind, source, raw):
    hbytes, era = header_bytes(raw, kind)
    h = checks.parse_header(hbytes)
    cold_ok = not checks.check_2_cold_key_signature(h, checks.Assumptions())
    evolutions = [t for t in range(2 ** kes.DEPTH)
                  if kes.verify(h.hot_vkey, t, h.header_body_bytes, h.body_signature)]
    fits = {}
    for spkp in CANDIDATES:
        constants = checks.Constants(spkp, MAX_KES_EVO, ACTIVE_SLOT_COEFF)
        kp = checks.kes_period_of(h.slot, constants)
        fits[spkp] = {
            "kp": kp,
            "t": kp - h.kes_period,
            "check_1": not checks.check_1_kes_window(h, constants),
            "check_3": not checks.check_3_kes_signature(h, constants) and kp >= h.kes_period,
        }
    # Every SlotsPerKESPeriod that would explain the one evolution that verifies:
    # slot div S = c0 + t  <=>  slot/(c0+t+1) < S <= slot/(c0+t)
    s_range = None
    if len(evolutions) == 1 and h.kes_period + evolutions[0] > 0:
        kp_needed = h.kes_period + evolutions[0]
        s_range = [h.slot // (kp_needed + 1) + 1, h.slot // kp_needed]
    leader = Fraction(checks.leader_value(h.vrf_output), 2 ** 256)
    return {
        "file": name,
        "source": source,
        "era_tag": era,
        "block_number": h.block_number,
        "slot": h.slot,
        "protocol_version": list(h.protocol_version),
        "c0": h.kes_period,
        "issue_number": h.sequence_number,
        "check_2": cold_ok,
        "evolutions_that_verify": evolutions,
        "by_slots_per_kes_period": fits,
        "slots_per_kes_period_range_that_fits": s_range,
        "shortest_form": run_cases._is_canonical(hbytes),
        "vrf_output_is_hash_of_gamma": proof_to_hash(h.vrf_proof) == h.vrf_output,
        "leader_value": float(leader),
        "leader_value_below_f": leader < ACTIVE_SLOT_COEFF,
    }


def main(cache, outdir):
    rows = []
    for name, kind, source in FILES:
        rows.append(examine(name, kind, source, open(f"{cache}/{name}", "rb").read()))

    def passes(row, spkp):
        fit = row["by_slots_per_kes_period"][spkp]
        return row["check_2"] and fit["check_1"] and fit["check_3"]

    fit_names = collections.OrderedDict()
    for spkp in CANDIDATES:
        fit_names[str(spkp)] = [r["file"] for r in rows if passes(r, spkp)]
    one_evolution = [r for r in rows if len(r["evolutions_that_verify"]) == 1]
    found = sorted(r["evolutions_that_verify"][0] for r in one_evolution)
    summary = collections.OrderedDict()
    summary["headers"] = len(rows)
    summary["check 2 passes"] = sum(r["check_2"] for r in rows)
    summary["body signature verifies at exactly one evolution"] = len(one_evolution)
    summary["those evolutions, sorted"] = found
    summary["checks 1 to 3 pass with SlotsPerKESPeriod (file names)"] = fit_names
    summary["checks 1 to 3 pass with at least one candidate"] = sum(
        any(passes(r, s) for s in CANDIDATES) for r in rows)
    summary["checks 1 to 3 pass with both candidates"] = sum(
        all(passes(r, s) for s in CANDIDATES) for r in rows)
    ranges = collections.OrderedDict()
    for spkp in CANDIDATES:
        group = [r["slots_per_kes_period_range_that_fits"] for r in rows if passes(r, spkp)]
        ranges[str(spkp)] = [max(lo for lo, _ in group), min(hi for _, hi in group)]
    summary["every SlotsPerKESPeriod that fits the whole group, lowest and highest"] = ranges
    summary["header_body in shortest definite-length CBOR form"] = sum(r["shortest_form"] for r in rows)
    summary["VRF output equals hash of Gamma"] = sum(r["vrf_output_is_hash_of_gamma"] for r in rows)
    summary["leader value / 2^256 below 1/20"] = sum(r["leader_value_below_f"] for r in rows)
    summary["largest leader value / 2^256"] = max(r["leader_value"] for r in rows)
    summary["issue numbers, min and max"] = [min(r["issue_number"] for r in rows),
                                            max(r["issue_number"] for r in rows)]
    summary["protocol versions"] = dict(collections.Counter(
        "%d.%d" % tuple(r["protocol_version"]) for r in rows))

    json.dump({"summary": summary, "headers": rows}, open(f"{outdir}/real-headers.json", "w"), indent=1)
    lines = ["| File | Slot | c0 | Evolutions that verify | t with 129,600 | t with 86,400 | Check 2 | Shortest form | p |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        f = r["by_slots_per_kes_period"]
        lines.append("| %s | %d | %d | %s | %d | %d | %s | %s | %.4f |" % (
            r["file"], r["slot"], r["c0"], ", ".join(map(str, r["evolutions_that_verify"])) or "none",
            f[129600]["t"], f[86400]["t"], "pass" if r["check_2"] else "FAIL",
            "yes" if r["shortest_form"] else "no", r["leader_value"]))
    open(f"{outdir}/real-headers.md", "w").write("\n".join(lines) + "\n")
    print(json.dumps(summary, indent=1))
    ok = (summary["check 2 passes"] == len(rows) and len(one_evolution) == len(rows)
          and summary["checks 1 to 3 pass with at least one candidate"] == len(rows))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
