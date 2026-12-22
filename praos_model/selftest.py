"""Self-tests that do not depend on the expected outcomes of the case file.

1. The VRF against the first example of draft-irtf-cfrg-vrf-03, appendix A.4.
2. Every check must bite: take each case that passes all checks, change one input,
   and require that the check in question reports a failure.
3. The leader comparison: the general path (sigma < 1) against hand-computed values,
   and against the exact path where sigma = 1.

Usage: python3 -m praos_model.selftest <header-test-cases.json>
"""
import copy
import json
import sys
from fractions import Fraction

from . import checks, run_cases, vrf03


def flip(data, index=0):
    out = bytearray(data)
    out[index] ^= 1
    return bytes(out)


def test_vrf_ietf_example():
    pk = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
    pi = bytes.fromhex(
        "b6b4699f87d56126c9117a7da55bd0085246f4c56dbc95d20172612e9d38e8d7"
        "ca65e573a126ed88d4e30a46f80a666854d675cf3ba81de0de043c3774f06156"
        "0f55edc256a787afe701677c0f602900")
    beta = bytes.fromhex(
        "5b49b554d05c0cd5a5325376b3387de59d924fd1e13ded44648ab33c21349a60"
        "3f25b84ec5ed887995b33da5e3bfcb87cd2f64521c4c62cf825cffabbe5d31cc")
    ok, out = vrf03.verify(pk, b"", pi)
    assert ok and out == beta, "IETF example 1 does not verify"
    assert not vrf03.verify(pk, b"\x00", pi)[0], "proof accepted for another input"
    assert not vrf03.verify(pk, b"", flip(pi, 40))[0], "tampered proof accepted"
    return 3


def names(failures):
    return {name for _, name, _ in failures}


def test_every_check_bites(path):
    cases = json.load(open(path))
    passing = []
    for case in cases:
        if case["expected"] != "pass":
            continue
        header = checks.parse_header(bytes.fromhex(case["header"]))
        constants, state = run_cases.inputs_of(case, header)
        assert checks.all_checks(header, constants, state) == [], case["title"]
        passing.append((header, constants, state))

    count = 0
    for header, constants, state in passing:
        hk = checks.pool_key_hash(header)
        kp = checks.kes_period_of(header.slot, constants)
        n = header.sequence_number
        sigma, registered = state.pool_distr[hk]

        def run(h=header, k=constants, s=state):
            return names(checks.all_checks(h, k, s))

        def with_header(**changes):
            h = copy.copy(header)
            for key, value in changes.items():
                setattr(h, key, value)
            return h

        def with_state(**changes):
            s = copy.copy(state)
            for key, value in changes.items():
                setattr(s, key, value)
            return s

        def with_constants(**changes):
            k = copy.copy(constants)
            for key, value in changes.items():
                setattr(k, key, value)
            return k

        expectations = [
            ("KESBeforeStart", run(h=with_header(kes_period=kp + 1))),
            ("KESAfterEnd", run(k=with_constants(max_kes_evo=0))),
            ("InvalidSignature", run(h=with_header(sigma=flip(header.sigma)))),
            ("InvalidSignature", run(h=with_header(sequence_number=n + 1))),
            ("InvalidKesSignature", run(h=with_header(body_signature=flip(header.body_signature)))),
            ("InvalidKesSignature", run(h=with_header(header_body_bytes=flip(header.header_body_bytes, 5)))),
            ("VRFKeyUnknown", run(s=with_state(pool_distr={}))),
            ("VRFKeyWrongVRFKey", run(s=with_state(pool_distr={hk: (sigma, flip(registered))}))),
            ("VRFKeyBadProof", run(s=with_state(epoch_nonce=flip(state.epoch_nonce)))),
            ("VRFKeyBadProof", run(h=with_header(vrf_output=flip(header.vrf_output)))),
            ("VRFKeyBadProof", run(h=with_header(slot=header.slot + 1))),
            ("VRFLeaderValueTooBig", run(k=with_constants(active_slot_coeff=Fraction(1, 10**80)))),
            ("CounterTooSmall", run(s=with_state(counters={hk: n + 1}))),
            ("NoCounterForKeyHash", run(s=with_state(counters={}, pool_distr={}))),
        ]
        if n >= 2:
            expectations.append(("CounterOverIncremented", run(s=with_state(counters={hk: n - 2}))))
        for wanted, got in expectations:
            assert wanted in got, f"{wanted} not reported, got {got}"
            count += 1
        # f = 1 always entitles; the issue number may be m or m + 1.
        assert "VRFLeaderValueTooBig" not in run(k=with_constants(active_slot_coeff=Fraction(1)))
        assert run(s=with_state(counters={hk: n - 1})) == set() if n >= 1 else True
        count += 2
    return len(passing), count


def test_leader_comparison(path):
    f, sigma = Fraction(1, 2), Fraction(1, 2)
    # 1 - (1/2)^(1/2) = 0.2928932188134524...
    below = int(Fraction(2928932188, 10**10) * 2**256)
    above = int(Fraction(2928932189, 10**10) * 2**256)
    assert checks.entitled_to_lead(below, 256, f, sigma) is True
    assert checks.entitled_to_lead(above, 256, f, sigma) is False
    assert checks.entitled_to_lead(0, 256, f, Fraction(0)) is False
    assert checks.entitled_to_lead(2**256 - 1, 256, Fraction(1), Fraction(1, 1000)) is True
    # The general path must agree with the exact path at sigma = 1 on real leader values.
    agree = 0
    for case in json.load(open(path)):
        try:
            header = checks.parse_header(bytes.fromhex(case["header"]))
        except checks.DecodeError:
            continue
        leader = checks.leader_value(header.vrf_output)
        f = Fraction(str(case["context"]["activeSlotCoeff"]))
        exact = Fraction(leader, 2**256) < f
        # sigma a hair below 1 forces the logarithm path; the threshold moves by far less
        # than the distance of any real value from it.
        general = checks.entitled_to_lead(leader, 256, f, Fraction(10**60 - 1, 10**60))
        assert general == exact, case["title"]
        agree += 1
    return agree


def main(path):
    print("VRF, IETF draft-03 example 1:", test_vrf_ietf_example(), "assertions passed")
    passing, count = test_every_check_bites(path)
    print(f"Every check bites: {count} single changes on {passing} passing cases, all detected")
    print("Leader comparison:", test_leader_comparison(path), "values, general path equals exact path")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
