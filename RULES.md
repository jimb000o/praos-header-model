# The Praos header checks

This is the text the model was built from. It was written for the page "Chain validity" of the Cardano Blueprint
(`src/consensus/chainvalid.md`).

Ouroboros Praos is the protocol of the Babbage and Conway eras (see the
[table of eras](https://github.com/cardano-scaling/cardano-blueprint/blob/main/src/consensus/README.md)). On top of a valid
[envelope](https://github.com/cardano-scaling/cardano-blueprint/blob/main/src/consensus/chainvalid.md), a header is valid for Praos if it passes
the eight checks below. In the formal specification they are the premises of
two rules: `OCERT`, which checks the operational certificate, and `PRTCL`,
which checks the VRF values. The rules do not order the checks, so two
implementations may name a different first failure for a header that fails
more than one. The Haskell node runs checks 1, 2, 3 and 8, then 4 to 7, and
stops at the first one that fails.

The checks read these fields of the `header_body`: `slot`; `issuer_vkey`, the
cold key of the stake pool; `vrf_vkey`; `vrf_result`, a VRF output and its
proof; and `operational_cert`, which holds `hot_vkey`, `sequence_number`,
`kes_period` and `sigma`. They also read the `body_signature` that follows the
`header_body`.

Three constants of the chain are used: `SlotsPerKESPeriod`, `MaxKESEvo` and
the active slot coefficient `f`.

## Checks that need only the header

1. **The certificate is in its validity window.** Let `kp` be `slot` divided
   by `SlotsPerKESPeriod`, rounded down, and `c0 = kes_period`. Then
   `c0 <= kp` and `kp < c0 + MaxKESEvo`.
1. **The cold key signed the certificate.** `sigma` is a valid Ed25519
   signature under `issuer_vkey` over 48 bytes: `hot_vkey`, then
   `sequence_number` and `kes_period`, each as 8 bytes, big-endian.
1. **The hot key signed the header body.** `body_signature` is a valid KES
   signature under `hot_vkey` over the `header_body`, for the evolution
   `t = kp - c0`. `t` is defined only if `c0 <= kp`. The KES scheme is the sum
   composition of Malkin, Micciancio and Miner over Ed25519 and Blake2b-256,
   six levels deep. A key therefore has 64 evolutions. `MaxKESEvo` is lower,
   62 in the Shelley specification, so check 1 keeps `t` below it. A signature
   is 448 bytes: the Ed25519 signature of the leaf, then for each level, from
   the lowest to the highest, the two verification keys of that level. The key
   of a level is the Blake2b-256 hash of its two child keys.

## Checks that need the state of the chain

These checks need three values that depend on the chain the header extends:
the stake distribution by pool that the ledger provides for `slot`; the epoch
nonce `eta0`, which changes only at the start of an epoch; and the map `cs`
from pools to the last certificate issue number seen on this chain.

4. **The pool is known.** Let `hk` be the Blake2b-224 hash of `issuer_vkey`.
   The stake distribution has an entry for `hk`. The entry gives the pool's
   relative stake `s` and the hash of its registered VRF key.
1. **The VRF key is the registered one.** The Blake2b-256 hash of `vrf_vkey`
   equals the registered hash.
1. **The VRF proof is valid.** The proof in `vrf_result` verifies under
   `vrf_vkey` for the input given here, and the output in `vrf_result` is the
   64-byte output that the proof certifies. The input is the Blake2b-256 hash
   of 40 bytes: `slot` as 8 bytes, big-endian, then `eta0`. If `eta0` is the
   neutral nonce, which has no bytes, the Haskell node hashes the 8 bytes of
   the slot alone. The VRF is ECVRF-ED25519-SHA512-Elligator2 with 80-byte
   proofs, as in version 03 of the IETF draft.
1. **The pool is entitled to lead the slot.** Let `l` be the Blake2b-256 hash
   of the byte `0x4c` (the letter L) followed by the VRF output, read as a
   big-endian number, and `p = l / 2^256`. Then `p < 1 - (1 - f)^s`. If
   `f = 1`, the check passes. The Haskell node evaluates the inequality in
   fixed-point arithmetic with 34 decimal digits, so an implementation that
   evaluates it exactly can differ from the node for a leader value at the
   boundary. See [Leadership check in Ouroboros
   Praos](https://github.com/cardano-scaling/cardano-blueprint/blob/main/src/consensus/forging.md).
1. **The certificate issue number moves by at most one.** Let
   `n = sequence_number`, and let `m` be `cs[hk]` if the map has an entry, or
   `0` if it has none and the pool has an entry in the stake distribution.
   Then `n = m` or `n = m + 1`. If neither has an entry, the header is
   invalid.

A valid header changes the state: `cs[hk]` becomes `n`, and a nonce derived
from the VRF output enters the evolving nonce. The evolution of the nonces is
not described here.

> [!WARNING]
>
> The formal specifications differ from this text in some byte-level points.
> This text follows the CDDL and the Haskell node.
>
> - VRF input: the Babbage and the consensus specification write `XOR` where
>   the node hashes the concatenation.
> - Leader value: the consensus specification divides by `2^512`, the range
>   of the 64-byte value that Shelley used. Since Babbage the value is a
>   32-byte hash, so the range is `2^256`.
> - The Shelley specification allows `2^7` KES evolutions, cites version 06
>   of the VRF draft and names BLAKE2b-224 for all verification keys. The
>   CDDL has a 448-byte KES signature, which is six levels, and a 32-byte
>   hash of the VRF key. The VRF proofs of the node verify as version 03.
