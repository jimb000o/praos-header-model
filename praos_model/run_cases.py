"""Run the model over Amaru's header cases and compare with the expected outcomes.

Usage: python3 -m praos_model.run_cases <header-test-cases.json> <output directory>

How the case file is read (it does not describe itself):
- `context.praosSlotsPerKESPeriod`, `context.praosMaxKESEvo`, `context.activeSlotCoeff`: constants.
- `context.nonce`: the epoch nonce. `context.ocertCounters`: the map `cs`.
- `context.vrfVKeyHash`: the registered VRF key hash of the issuing pool.
- The issuing pool holds all the stake (sigma = 1). The file does not say so; Amaru's
  test harness does (`crates/amaru-ouroboros/tests/validation.rs`, struct `GeneratorContext`
  and function `mock_ledger_state`, at commit 34bc879).
- `ledgerState: "missingPool"`: the stake distribution has no entry for the pool.
- `ledgerState: "failing"`: no stake distribution is available at all.
- `expected`: "pass", {"error": name} with Amaru's own error name, or {"decodeError": text}.
"""
import collections
import json
import sys
from dataclasses import asdict
from fractions import Fraction

from . import checks, kes

# Amaru's error names -> (check number, failure name of the formal specification).
# This mapping is a reading of the names and of the `description` fields.
EXPECTED_TO_CHECK = {
    "Expired": (1, "KESAfterEnd"),
    "StartsInTheFuture": (1, "KESBeforeStart"),
    "InvalidSignature": (2, "InvalidSignature"),
    "InvalidKesSignature": (3, "InvalidKesSignature"),
    "UnknownPool": (4, "VRFKeyUnknown"),
    "KnownLeaderVrf": (5, "VRFKeyWrongVRFKey"),
    "VrfProof(": (6, "VRFKeyBadProof"),
    "InsufficientLeaderStake": (7, "VRFLeaderValueTooBig"),
    "SequenceNumberTooSmall": (8, "CounterTooSmall"),
    "SequenceNumberTooFarAhead": (8, "CounterOverIncremented"),
}


def expected_of(case):
    exp = case["expected"]
    if exp == "pass":
        return ("pass", None)
    if "decodeError" in exp:
        return ("decode", exp["decodeError"])
    name = exp["error"]
    if name == "PoolError":
        return ("no-ledger-view", name)
    for prefix, target in EXPECTED_TO_CHECK.items():
        if name.startswith(prefix):
            return ("fail", target)
    return ("unmapped", name)


def inputs_of(case, header):
    ctx = case["context"]
    constants = checks.Constants(
        slots_per_kes_period=ctx["praosSlotsPerKESPeriod"],
        max_kes_evo=ctx["praosMaxKESEvo"],
        active_slot_coeff=Fraction(str(ctx["activeSlotCoeff"])),
    )
    ledger = case.get("ledgerState")
    if ledger == "failing":
        pool_distr = None
    elif ledger == "missingPool":
        pool_distr = {}
    else:
        pool_distr = {checks.pool_key_hash(header): (Fraction(1), bytes.fromhex(ctx["vrfVKeyHash"]))}
    state = checks.ChainState(
        pool_distr=pool_distr,
        epoch_nonce=bytes.fromhex(ctx["nonce"]),
        counters={bytes.fromhex(k): v for k, v in ctx["ocertCounters"].items()},
    )
    return constants, state


def run_case(case, assumptions):
    """Returns (status, failures). status: pass | fail | decode | no-ledger-view."""
    try:
        header = checks.parse_header(bytes.fromhex(case["header"]))
    except checks.DecodeError as error:
        return "decode", [(0, "DecodeError", str(error))], None
    constants, state = inputs_of(case, header)
    if state.pool_distr is None:
        return "no-ledger-view", [], header
    failures = checks.all_checks(header, constants, state, assumptions)
    return ("fail" if failures else "pass"), failures, header


def verdict(case, status, failures):
    kind, target = expected_of(case)
    if kind == "pass":
        return "agree" if status == "pass" else "DISAGREE"
    if kind == "decode":
        return "agree" if status == "decode" else "DISAGREE"
    if kind == "no-ledger-view":
        return "agree" if status == "no-ledger-view" else "DISAGREE"
    if kind == "fail":
        if status != "fail":
            return "DISAGREE"
        names = {(number, name) for number, name, _ in failures}
        if target not in names:
            return "DISAGREE"
        return "agree" if len(names) == 1 else "agree+extra"
    return "UNMAPPED"


# Two orders in which a validator that stops at the first failure could run the checks.
# "node" is the order of the Haskell node (IntersectMBO/ouroboros-consensus at 111b5c3,
# .../Ouroboros/Consensus/Protocol/PolyPraos.hs, `updateChainDepStatePolyPraos`,
# `doValidateKESSignature'`, `doValidateVRFSignature`). "vrf-first" is the other way round.
ORDERS = collections.OrderedDict([
    ("vrf-first", (4, 5, 6, 7, 1, 2, 3, 8)),
    ("node", (1, 2, 3, 8, 4, 5, 6, 7)),
])


def first_failure(failures, order):
    """The failure a validator would report if it ran the checks in `order` and stopped at
    the first one that fails. Inside check 1 the lower bound comes first, as in the node."""
    for number in order:
        for n, name, _ in failures:
            if n == number:
                return (n, name)
    return None


def mutation_of(case):
    title = case["title"]
    return title[title.rfind("(") + 1:-1] if title.startswith("haskell vector") else "hand-written"


def main(path, outdir):
    cases = json.load(open(path))
    primary = checks.Assumptions()
    rows, tally = [], collections.Counter()
    for index, case in enumerate(cases):
        status, failures, header = run_case(case, primary)
        v = verdict(case, status, failures)
        tally[v] += 1
        rows.append({
            "index": index,
            "title": case["title"],
            "mutation": mutation_of(case),
            "expected": case["expected"],
            "model_status": status,
            "model_failures": [[n, name, detail] for n, name, detail in failures],
            "verdict": v,
        })

    # ---- which order of checks do the expected reasons follow?
    order_stats = collections.OrderedDict()
    failing = [(i, c) for i, c in enumerate(cases) if expected_of(c)[0] == "fail"]
    for label, order in ORDERS.items():
        other = []
        for index, case in failing:
            first = first_failure([tuple(f) for f in rows[index]["model_failures"]], order)
            if first != expected_of(case)[1]:
                other.append(index)
        order_stats[label] = {"order": list(order),
                              "cases whose expected reason is the first failure": len(failing) - len(other),
                              "cases where another reason would come first": other}
    order_stats["cases with an expected reason"] = len(failing)

    # ---- the same verdicts with the node's arithmetic in check 7
    node_mode = checks.Assumptions(leader_arithmetic="node")
    node_tally, node_differs = collections.Counter(), []
    for index, case in enumerate(cases):
        status, failures, _ = run_case(case, node_mode)
        node_tally[verdict(case, status, failures)] += 1
        if [[n, name] for n, name, _ in failures] != [f[:2] for f in rows[index]["model_failures"]]:
            node_differs.append(index)

    # ---- the open points: how many cases does each candidate satisfy?
    experiments = collections.OrderedDict()
    decoded = []
    for case in cases:
        try:
            header = checks.parse_header(bytes.fromhex(case["header"]))
        except checks.DecodeError:
            continue
        constants, state = inputs_of(case, header)
        decoded.append((case, header, constants, state))

    o1 = collections.OrderedDict()
    for how in ("hash-concat", "xor-pad-left", "xor-pad-right"):
        ok = 0
        for case, header, constants, state in decoded:
            alpha = checks.vrf_input(header.slot, state.epoch_nonce, how)
            good, result = checks.vrf03.verify(header.vrf_vkey, alpha, header.vrf_proof)
            ok += bool(good and result == header.vrf_output)
        o1[how] = ok
    experiments["O1 VRF input: proofs that verify, of %d decoded headers" % len(decoded)] = o1

    o2 = collections.OrderedDict()
    for how in ("raw", "cbor"):
        o2[how] = sum(kes.ed25519_verify(h.issuer_vkey, checks.ocert_message(h, how), h.sigma)
                      for _, h, _, _ in decoded)
    experiments["O2 certificate bytes: cold-key signatures that verify, of %d" % len(decoded)] = o2

    o3 = collections.OrderedDict()
    for bits in (256, 512):
        entitled = collections.Counter()
        for case, header, constants, state in decoded:
            kind, target = expected_of(case)
            ok = checks.entitled_to_lead(checks.leader_value(header.vrf_output), bits,
                                         constants.active_slot_coeff, Fraction(1))
            label = "expected InsufficientLeaderStake" if target == (7, "VRFLeaderValueTooBig") else \
                    ("expected pass" if kind == "pass" else "other expectation")
            entitled[f"{label}: {'entitled' if ok else 'not entitled'}"] += 1
        o3[f"range 2^{bits}"] = dict(sorted(entitled.items()))
    experiments["O3 leader value range (sigma = 1)"] = o3

    o4 = collections.Counter()
    for case, header, constants, state in decoded:
        t = checks.kes_period_of(header.slot, constants) - header.kes_period
        good = kes.verify(header.hot_vkey, t, header.header_body_bytes, header.body_signature)
        o4[f"{'verifies' if good else 'does not verify'} (expected {expected_of(case)[1] and expected_of(case)[1][1] if expected_of(case)[0]=='fail' else expected_of(case)[0]})"] += 1
    experiments["O4 KES layout, depth 6: body signatures"] = dict(sorted(o4.items()))

    o6 = collections.OrderedDict()
    for size in (32, 28):
        o6[f"Blake2b-{size * 8}"] = sum(
            checks.blake2b(h.vrf_vkey, size) == bytes.fromhex(c["context"]["vrfVKeyHash"])
            for c, h, _, _ in decoded)
    experiments["O6 VRF key hash equals context.vrfVKeyHash, of %d" % len(decoded)] = o6

    facts = collections.OrderedDict()
    facts["cases"] = len(cases)
    facts["decoded headers"] = len(decoded)
    facts["VRF output lengths"] = dict(collections.Counter(len(h.vrf_output) for _, h, _, _ in decoded))
    facts["evolution t = kp - c0, min and max over decoded headers"] = [
        min(checks.kes_period_of(h.slot, k) - h.kes_period for _, h, k, _ in decoded),
        max(checks.kes_period_of(h.slot, k) - h.kes_period for _, h, k, _ in decoded)]
    facts["headers whose pool has no entry in ocertCounters"] = sum(
        checks.pool_key_hash(h) not in s.counters for _, h, _, s in decoded)
    facts["header_body is in shortest definite-length CBOR form"] = sum(
        _is_canonical(bytes.fromhex(c["header"])) for c, _, _, _ in decoded)

    summary = {
        "assumptions": asdict(primary),
        "tally": dict(tally),
        "tally with the node's arithmetic in check 7": dict(node_tally),
        "cases where the node's arithmetic changes a failure": node_differs,
        "order of the expected reasons": order_stats,
        "by_mutation": {m: dict(collections.Counter(r["verdict"] for r in rows if r["mutation"] == m))
                        for m in sorted({r["mutation"] for r in rows})},
        "facts": facts,
        "experiments": experiments,
    }
    json.dump({"summary": summary, "cases": rows}, open(f"{outdir}/results.json", "w"), indent=1)

    lines = ["| # | Title | Expected | Model | Verdict |", "|---|---|---|---|---|"]
    for r in rows:
        exp = r["expected"] if isinstance(r["expected"], str) else next(iter(r["expected"].values()))
        model = r["model_status"] if not r["model_failures"] else "; ".join(
            f"{n}:{name}" for n, name, _ in r["model_failures"])
        lines.append(f"| {r['index']} | {r['title']} | {exp} | {model} | {r['verdict']} |")
    open(f"{outdir}/table.md", "w").write("\n".join(lines) + "\n")

    print(json.dumps(summary, indent=1))
    return 0


def _is_canonical(raw):
    """True if re-encoding the header body with shortest heads and definite lengths gives the same bytes."""
    from . import cbor

    def enc(item):
        if item.kind == "uint":
            return checks._cbor_uint(item.value)
        if item.kind == "bytes":
            head = checks._cbor_uint(len(item.value))
            return bytes([head[0] | 0x40]) + head[1:] + item.value
        if item.kind == "null":
            return b"\xf6"
        if item.kind == "array":
            head = checks._cbor_uint(len(item.value))
            return bytes([head[0] | 0x80]) + head[1:] + b"".join(enc(i) for i in item.value)
        raise ValueError(item.kind)

    top = cbor.decode(raw)
    body = top.value[0]
    return enc(body) == raw[body.start:body.end]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
