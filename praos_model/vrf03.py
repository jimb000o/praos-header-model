"""ECVRF-ED25519-SHA512-Elligator2, verification only.

Written from draft-irtf-cfrg-vrf-03:
  section 5.3      ECVRF_verify
  section 5.2      ECVRF_proof_to_hash
  section 5.4.1.2  ECVRF_hash_to_curve_elligator2_25519
  section 5.4.3    ECVRF_hash_points
  section 5.4.4    ECVRF_decode_proof
  section 5.5      suite_string = 0x04, cofactor 8, n = 16, qLen = ptLen = 32
"""
import hashlib

from . import ed25519_math as ed

SUITE = b"\x04"


def hash_to_curve_elligator2(pk_string, alpha):
    h = hashlib.sha512(SUITE + b"\x01" + pk_string + alpha).digest()
    truncated = bytearray(h[:32])
    truncated[31] &= 0x7F
    r = int.from_bytes(truncated, "little")
    p, a = ed.P, ed.A_MONT
    u = (-a * ed.inv(1 + 2 * r * r)) % p
    w = u * (u * u + a * u + 1) % p
    final_u = u if ed.legendre(w) == 1 else (-a - u) % p
    y = (final_u - 1) * ed.inv(final_u + 1) % p
    h_prelim = ed.decode(int.to_bytes(y, 32, "little"))
    if h_prelim is None:
        return None
    return ed.mul(8, h_prelim)


def verify(pk_string, alpha, proof):
    """Returns (True, beta) or (False, reason). beta is the 64-byte VRF output."""
    if len(proof) != 80:
        return False, "proof is not 80 bytes"
    y_point = ed.decode(pk_string)
    if y_point is None:
        return False, "verification key is not a curve point"
    gamma = ed.decode(proof[:32])
    if gamma is None:
        return False, "Gamma is not a curve point"
    c = int.from_bytes(proof[32:48], "little")
    s = int.from_bytes(proof[48:80], "little")
    h_point = hash_to_curve_elligator2(pk_string, alpha)
    if h_point is None:
        return False, "hash to curve failed"
    u = ed.add(ed.mul(s, ed.B), ed.neg(ed.mul(c, y_point)))
    v = ed.add(ed.mul(s, h_point), ed.neg(ed.mul(c, gamma)))
    digest = hashlib.sha512(
        SUITE + b"\x02" + ed.encode(h_point) + ed.encode(gamma) + ed.encode(u) + ed.encode(v)
    ).digest()
    if int.from_bytes(digest[:16], "little") != c:
        return False, "challenge does not match"
    beta = hashlib.sha512(SUITE + b"\x03" + ed.encode(ed.mul(8, gamma))).digest()
    return True, beta
