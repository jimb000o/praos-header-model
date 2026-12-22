"""KES verification: the iterated sum composition of Malkin, Micciancio and Miner
(eprint 2001/034, section 3.1) over Ed25519 and Blake2b-256.

Depth 6, because the CDDL fixes `kes_signature` at 448 bytes = 64 + 6 * 64.

The byte layout below (child signature, then the two verification keys of the
level) is not taken from a published specification. It is point O4 in `README.md`:
tested on the header cases and the real headers, then confirmed in the source of
IntersectMBO/cardano-base at f871acf.
"""
import hashlib

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

DEPTH = 6
SIGNATURE_SIZE = 64 + DEPTH * 64


def blake2b_256(data):
    return hashlib.blake2b(data, digest_size=32).digest()


def ed25519_verify(vk, message, signature):
    if len(vk) != 32 or len(signature) != 64:
        return False
    try:
        Ed25519PublicKey.from_public_bytes(vk).verify(signature, message)
        return True
    except (InvalidSignature, ValueError):
        return False


def verify(vk, period, message, signature, depth=DEPTH):
    """True if `signature` is valid for `message` at evolution `period` under `vk`."""
    if period < 0 or period >= 2**depth:
        return False
    if len(signature) != 64 + depth * 64:
        return False
    if depth == 0:
        return ed25519_verify(vk, message, signature)
    child = signature[:-64]
    vk0, vk1 = signature[-64:-32], signature[-32:]
    if blake2b_256(vk0 + vk1) != vk:
        return False
    half = 2 ** (depth - 1)
    if period < half:
        return verify(vk0, period, message, child, depth - 1)
    return verify(vk1, period - half, message, child, depth - 1)
