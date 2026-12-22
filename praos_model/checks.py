"""The eight Praos header checks of `RULES.md`, one function each.

Every check returns a list of failures. A failure is (check number, name, detail).
The names are the predicate failures of the formal consensus specification
(rules OCERT and PRTCL). The checks are independent: all of them are evaluated,
and the caller sees every failure, because the specification gives no order.
"""
import hashlib
from dataclasses import dataclass, field
from decimal import Decimal, getcontext
from fractions import Fraction

from . import cbor, kes, node_arith, vrf03


class DecodeError(Exception):
    """The bytes are not a header as the CDDL defines it."""


def blake2b(data, size):
    return hashlib.blake2b(data, digest_size=size).digest()


# --------------------------------------------------------------------------- header


@dataclass
class Header:
    block_number: int
    slot: int
    prev_hash: bytes | None
    issuer_vkey: bytes
    vrf_vkey: bytes
    vrf_output: bytes
    vrf_proof: bytes
    body_size: int
    body_hash: bytes
    hot_vkey: bytes
    sequence_number: int
    kes_period: int
    sigma: bytes
    protocol_version: tuple
    body_signature: bytes
    header_body_bytes: bytes  # the encoding of `header_body` exactly as received


def _expect(item, kind, what, size=None):
    if item.kind != kind:
        raise DecodeError(f"{what}: expected {kind}, got {item.kind}")
    if size is not None and len(item.value) != size:
        raise DecodeError(f"{what}: expected exactly {size} bytes, got {len(item.value)}")
    return item.value


def parse_header(raw):
    """Decode `header = [header_body, body_signature]` with the sizes of conway.cddl."""
    try:
        top = cbor.decode(raw)
    except cbor.CborError as error:
        raise DecodeError(str(error)) from error
    parts = _expect(top, "array", "header")
    if len(parts) != 2:
        raise DecodeError(f"header: expected 2 elements, got {len(parts)}")
    body_item, sig_item = parts
    body = _expect(body_item, "array", "header_body")
    if len(body) != 10:
        raise DecodeError(f"header_body: expected 10 elements, got {len(body)}")
    vrf = _expect(body[5], "array", "vrf_result")
    if len(vrf) != 2:
        raise DecodeError("vrf_result: expected 2 elements")
    ocert = _expect(body[8], "array", "operational_cert")
    if len(ocert) != 4:
        raise DecodeError("operational_cert: expected 4 elements")
    pv = _expect(body[9], "array", "protocol_version")
    if len(pv) != 2:
        raise DecodeError("protocol_version: expected 2 elements")
    prev = None if body[2].kind == "null" else _expect(body[2], "bytes", "prev_hash", 32)
    return Header(
        block_number=_expect(body[0], "uint", "block_number"),
        slot=_expect(body[1], "uint", "slot"),
        prev_hash=prev,
        issuer_vkey=_expect(body[3], "bytes", "issuer_vkey", 32),
        vrf_vkey=_expect(body[4], "bytes", "vrf_vkey", 32),
        # conway.cddl: vrf_cert = [bytes, bytes .size 80]. The output has no size there.
        vrf_output=_expect(vrf[0], "bytes", "vrf_result output"),
        vrf_proof=_expect(vrf[1], "bytes", "vrf_result proof", 80),
        body_size=_expect(body[6], "uint", "block_body_size"),
        body_hash=_expect(body[7], "bytes", "block_body_hash", 32),
        hot_vkey=_expect(ocert[0], "bytes", "hot_vkey", 32),
        sequence_number=_expect(ocert[1], "uint", "sequence_number"),
        kes_period=_expect(ocert[2], "uint", "kes_period"),
        sigma=_expect(ocert[3], "bytes", "operational_cert sigma", 64),
        protocol_version=(_expect(pv[0], "uint", "major"), _expect(pv[1], "uint", "minor")),
        body_signature=_expect(sig_item, "bytes", "body_signature", kes.SIGNATURE_SIZE),
        header_body_bytes=bytes(raw[body_item.start:body_item.end]),
    )


# --------------------------------------------------------------------------- inputs


@dataclass
class Constants:
    slots_per_kes_period: int
    max_kes_evo: int
    active_slot_coeff: Fraction


@dataclass
class ChainState:
    # pool key hash (28 bytes) -> (relative stake, registered VRF key hash)
    pool_distr: dict
    epoch_nonce: bytes
    # pool key hash (28 bytes) -> last certificate issue number seen
    counters: dict


@dataclass
class Assumptions:
    """The six byte-level points listed in README.md. The defaults are the candidates
    that were named as the likely ones before the model was run."""

    vrf_input: str = "hash-concat"   # O1: "hash-concat" | "xor-pad-left" | "xor-pad-right"
    ocert_message: str = "raw"       # O2: "raw" | "cbor"
    leader_range_bits: int = 256     # O3: 256 | 512
    vrf_keyhash_size: int = 32       # O6: 32 | 28
    # Check 7: "exact" decides the inequality as written; "node" uses the fixed-point
    # arithmetic of the Haskell node (node_arith.py). They differ only at the boundary.
    leader_arithmetic: str = "exact"
    # O4 (KES layout) and O5 (VRF draft-03) are fixed in kes.py and vrf03.py.


def kes_period_of(slot, constants):
    return slot // constants.slots_per_kes_period


def pool_key_hash(header):
    return blake2b(header.issuer_vkey, 28)


def vrf_input(slot, epoch_nonce, how):
    slot8 = slot.to_bytes(8, "big")
    if how == "hash-concat":
        return blake2b(slot8 + epoch_nonce, 32)
    if how == "xor-pad-left":
        padded = slot.to_bytes(32, "big")
    elif how == "xor-pad-right":
        padded = slot8 + bytes(24)
    else:
        raise ValueError(how)
    return bytes(a ^ b for a, b in zip(padded, epoch_nonce))


def _cbor_uint(n):
    if n < 24:
        return bytes([n])
    for info, size in ((24, 1), (25, 2), (26, 4), (27, 8)):
        if n < 1 << (8 * size):
            return bytes([info]) + n.to_bytes(size, "big")
    raise ValueError("integer too large")


def ocert_message(header, how):
    if how == "raw":
        return (header.hot_vkey + header.sequence_number.to_bytes(8, "big")
                + header.kes_period.to_bytes(8, "big"))
    if how == "cbor":
        return (b"\x83" + b"\x58\x20" + header.hot_vkey + _cbor_uint(header.sequence_number)
                + _cbor_uint(header.kes_period))
    raise ValueError(how)


def leader_value(vrf_output):
    return int.from_bytes(blake2b(b"L" + vrf_output, 32), "big")


def nonce_value(vrf_output):
    """hash("N" | output). Not used by any check; here for completeness."""
    return blake2b(b"N" + vrf_output, 32)


def entitled_to_lead(leader_nat, range_bits, f, sigma):
    """p < 1 - (1 - f)^sigma, decided exactly where possible.

    Returns True, False, or None if the two sides are too close to tell at the
    precision used (never seen in the cases).
    """
    if f == 1:
        return True
    p = Fraction(leader_nat, 2**range_bits)
    if sigma == 1:
        return p < f
    if sigma == 0:
        return False
    getcontext().prec = 120
    one_minus_p = Decimal(p.denominator - p.numerator) / Decimal(p.denominator)
    lhs = one_minus_p.ln()                                               # ln(1 - p)
    rhs = (Decimal(sigma.numerator) / Decimal(sigma.denominator)) * (
        Decimal(f.denominator - f.numerator) / Decimal(f.denominator)).ln()  # sigma * ln(1 - f)
    if abs(lhs - rhs) < Decimal(10) ** -100:
        return None
    return lhs > rhs


# --------------------------------------------------------------------------- the checks


def check_1_kes_window(header, constants):
    kp, c0 = kes_period_of(header.slot, constants), header.kes_period
    failures = []
    if not c0 <= kp:
        failures.append((1, "KESBeforeStart", f"kp={kp} < c0={c0}"))
    if not kp < c0 + constants.max_kes_evo:
        failures.append((1, "KESAfterEnd", f"kp={kp} >= c0+MaxKESEvo={c0 + constants.max_kes_evo}"))
    return failures


def check_2_cold_key_signature(header, assumptions):
    message = ocert_message(header, assumptions.ocert_message)
    if kes.ed25519_verify(header.issuer_vkey, message, header.sigma):
        return []
    return [(2, "InvalidSignature", "sigma does not verify under issuer_vkey")]


def check_3_kes_signature(header, constants):
    t = kes_period_of(header.slot, constants) - header.kes_period
    if t < 0:
        # The specification subtracts natural numbers, so t exists only if c0 <= kp.
        # That condition is check 1; nothing is left to evaluate here.
        return []
    if kes.verify(header.hot_vkey, t, header.header_body_bytes, header.body_signature):
        return []
    return [(3, "InvalidKesSignature", f"body_signature does not verify at evolution t={t}")]


def check_4_pool_known(header, state):
    if pool_key_hash(header) in state.pool_distr:
        return []
    return [(4, "VRFKeyUnknown", "no entry for the pool in the stake distribution")]


def check_5_vrf_key_registered(header, state, assumptions):
    entry = state.pool_distr.get(pool_key_hash(header))
    if entry is None:
        return []  # nothing to compare with; check 4 reports it
    _, registered = entry
    if blake2b(header.vrf_vkey, assumptions.vrf_keyhash_size) == registered:
        return []
    return [(5, "VRFKeyWrongVRFKey", "hash of vrf_vkey differs from the registered hash")]


def check_6_vrf_proof(header, state, assumptions):
    alpha = vrf_input(header.slot, state.epoch_nonce, assumptions.vrf_input)
    ok, result = vrf03.verify(header.vrf_vkey, alpha, header.vrf_proof)
    if not ok:
        return [(6, "VRFKeyBadProof", result)]
    if result != header.vrf_output:
        return [(6, "VRFKeyBadProof", "the output in the header is not the one the proof certifies")]
    return []


def check_7_leader(header, constants, state, assumptions):
    entry = state.pool_distr.get(pool_key_hash(header))
    if entry is None:
        return []  # no stake to compare with; check 4 reports it
    sigma, _ = entry
    if assumptions.leader_arithmetic == "node":
        verdict = node_arith.check_leader(leader_value(header.vrf_output),
                                          2 ** assumptions.leader_range_bits, sigma,
                                          constants.active_slot_coeff)["eligible"]
    else:
        verdict = entitled_to_lead(leader_value(header.vrf_output), assumptions.leader_range_bits,
                                   constants.active_slot_coeff, sigma)
    if verdict is True:
        return []
    if verdict is None:
        return [(7, "Undecided", "leader value too close to the threshold for this model")]
    return [(7, "VRFLeaderValueTooBig", "p >= 1 - (1 - f)^sigma")]


def check_8_issue_number(header, state):
    hk, n = pool_key_hash(header), header.sequence_number
    if hk in state.counters:
        m = state.counters[hk]
    elif hk in state.pool_distr:
        m = 0
    else:
        return [(8, "NoCounterForKeyHash", "no counter and the pool is not registered")]
    if n < m:
        return [(8, "CounterTooSmall", f"n={n} < m={m}")]
    if n > m + 1:
        return [(8, "CounterOverIncremented", f"n={n} > m+1={m + 1}")]
    return []


def all_checks(header, constants, state, assumptions=None):
    a = assumptions or Assumptions()
    return (check_1_kes_window(header, constants)
            + check_2_cold_key_signature(header, a)
            + check_3_kes_signature(header, constants)
            + check_4_pool_known(header, state)
            + check_5_vrf_key_registered(header, state, a)
            + check_6_vrf_proof(header, state, a)
            + check_7_leader(header, constants, state, a)
            + check_8_issue_number(header, state))
