# Model of the Praos header checks

A small executable model, in Python, of the eight checks a Cardano node makes on a Praos block header. The checks
are written down in `RULES.md`.

AI coding agents did most of the writing and building, under human direction. Every number below can be
reproduced with one command.

| What | Result |
|---|---|
| 107 header cases from Amaru (99 generated from the Haskell node, 8 written by hand) | accept or reject agrees on all 107 |
| 16 real headers that fit the KES period of the public networks (129,600 slots) | checks 1 to 3 pass on all 16 |
| 4 more real headers that fit only another KES period | the signature layout is confirmed, nothing more |
| 16 leader thresholds from the Haskell node's libraries | 16 with the node's fixed-point arithmetic, 12 with exact arithmetic |

Not tested: a certificate issue number one above the stored one, headers that are not in the shortest CBOR form,
and checks 4 to 8 on real headers.

## Run

```sh
./run.sh
```

One command. It downloads 22 test files at pinned commits, checks the SHA-256 of each, runs the self-tests and
three test sets, and writes the results into `out/`.

Needs `python3` (3.10 or later; run here with 3.13.18), the Python package `cryptography` (run here with 50.0.1),
`curl` and `sha256sum`. It takes well under a minute.

## The three test sets

| Test set | Data | What it tests | Result file |
|---|---|---|---|
| 107 header cases | Amaru, `header-test-cases.json` | All eight checks: accept or reject, and which check fails | `out/table.md`, `out/summary.json` |
| 20 real headers | Amaru (5 preprod, 1 mainnet), Pallas (10 Babbage and 4 Conway blocks) | Checks 1 to 3 at KES evolutions 5 to 55 | `out/real-headers.md` |
| 16 threshold rows | Amaru, `leader-thresholds.tsv` | Check 7 for stake below 100%, in two arithmetics | `out/thresholds.md` |

## What is in it

| File | What it does | Written from |
|---|---|---|
| `praos_model/checks.py` | The header decoder and the eight checks, one function each | `RULES.md`; conway.cddl for the sizes |
| `praos_model/vrf03.py` | VRF verification, ECVRF-ED25519-SHA512-Elligator2 | draft-irtf-cfrg-vrf-03, sections 5.2 to 5.5 |
| `praos_model/ed25519_math.py` | Curve arithmetic for the VRF | RFC 8032, section 5.1 |
| `praos_model/kes.py` | KES verification, sum composition, depth 6 | eprint 2001/034, section 3.1; for the byte layout see O4 below |
| `praos_model/cbor.py` | A CBOR reader that keeps byte positions | RFC 8949 |
| `praos_model/node_arith.py` | Check 7 in the node's fixed-point arithmetic (second mode) | new Python, written after reading three files of the Haskell node, named in its first lines |
| `praos_model/run_cases.py` | The 107 cases: runs the checks, compares, counts the open points, compares two orders of checks | see its first lines for how the file is read |
| `praos_model/real_headers.py` | The 20 real headers | see its first lines |
| `praos_model/thresholds.py` | The 16 threshold rows, exact mode and node mode | see its first lines |
| `praos_model/selftest.py` | Tests that do not use the expected outcomes | see below |
| `data-sources.txt` | The 22 files: SHA-256, source repository, commit, licence | |

Library used for cryptographic primitives: **`cryptography`** (Ed25519 signature verification) and Python's
`hashlib` (Blake2b, SHA-512). The VRF, the KES composition and the fixed-point arithmetic are written here.

## Where the rules came from, in order

1. The first version of the text was written from the published specifications only: the consensus, Shelley and
   Babbage specifications and the CDDL.
2. Six byte-level points stayed open. The candidates for them came from what the AI agents knew of the Haskell
   node, not from a document. Each was tested on the 107 cases:

   | Point | What the data supports |
   |---|---|
   | O1, VRF input | Blake2b-256 of the slot (8 bytes, big-endian) followed by the epoch nonce |
   | O2, bytes the cold key signs | hot key, issue number, period: 48 bytes, not CBOR |
   | O3, range of the leader value | `2^256` |
   | O4, KES signature | six levels, child signature first, then the two verification keys of the level |
   | O5, VRF version | draft 03 of the IETF text |
   | O6, hash of the VRF key | 32 bytes |

3. Then the Haskell node's source was read to confirm those points, and to write `node_arith.py`:
   IntersectMBO/cardano-ledger at `03f4706`, IntersectMBO/ouroboros-consensus at `111b5c3` and
   IntersectMBO/cardano-base at `f871acf`.

After the first run one thing changed in the checks: check 3 is not evaluated when the certificate starts in the
future, because the evolution is then undefined. It turned no disagreement into an agreement.

The reasons named in the 107 cases are not evidence for the order of checks in the Haskell node: in 5 of the 63
failing cases that order would name another reason first. The cases are evidence for accept or reject.

Amaru's validation code (`crates/amaru-ouroboros/src/praos/`) was not opened. Of Amaru, only test data and one
test harness file were read (`crates/amaru-ouroboros/tests/validation.rs` at `34bc879`), to learn that the issuing
pool of the 107 cases is assumed to hold all the stake.

## Which bytes the KES signature covers

The model verifies `body_signature` over the bytes of `header_body` **as received**.

The Haskell node does not. Before the Dijkstra era it decodes the body and verifies over its own encoding of it
(`serialize'` in IntersectMBO/cardano-ledger at `03f4706`,
`libs/cardano-protocol/src/Cardano/Protocol/Praos/BlockHeader.hs`, line 122). cardano-blueprint pull request 102
says the same. The Leios header in the same package uses the original bytes (`Leios/BlockHeader.hs`, line 166).

The two give the same answer only if the received bytes are the ones the node's encoder would write. All 106
decodable cases and all 20 real headers are in the shortest definite-length form, and their signatures verify over
those bytes. So this difference is **not tested** by any data here: for a header in another encoding, this model
and a node before Dijkstra can disagree in both directions.

## Self-tests

1. The VRF reproduces the first example of the IETF draft (appendix A.4).
2. Every check bites: on each of the 42 cases that pass, one input is changed at a time (17 changes), and the
   check in question must report it. 714 changes, all detected.
3. The leader comparison for stake below 100% is checked against hand-computed values, and against the exact
   comparison on the 106 leader values of the cases.

## Limits

- A model, not production code: not constant time, no protection against anything.
- Verification only. It never signs.
- Exact mode of check 7 uses 120 decimal digits and reports "undecided" if the two sides are closer than 1e-100.
- Node mode of check 7 follows the node's arithmetic as read at one commit. It equals the file's intermediate
  numbers on all 16 rows, all for f = 1/20. Other values of f are not tested against the node.
- The real headers are tested without the state of the chain, so only checks 1 to 3 and two parts of checks 6
  and 7 that need no state. For four of them the network, and so the length of a KES period, is not known.
- The header is decoded with the sizes of `conway.cddl`. Indefinite-length byte strings are not supported.

## The test data and its licences

Nothing is copied into this repository. `run.sh` downloads every file into `cache/`, which git ignores, and
refuses to run if a hash differs. `data-sources.txt` has the list.

| Source | Commit | Licence | Files |
|---|---|---|---|
| pragma-org/amaru | `ac0fb25cd8e16e199dd3edf23c3a7e77dfaf620d` | Apache-2.0 (`LICENSE` at the root) | `header-test-cases.json`, `leader-thresholds.tsv`, `mainnet_blockheader_10817298.cbor`, five `preprod_*.cbor` |
| txpipe/pallas | `ec60e79f96d24a2c1bf27d9c48dc94a9030830d8` | Apache-2.0 (`LICENSE` at the root) | `test_data/babbage1.block` to `babbage10.block`, `conway1.block` to `conway4.block` |

The files in `out/` quote the title and expected outcome of each case, the file names, slots and counters of the
real headers, and the numbers of the threshold rows.

The Haskell node's source that was read is Apache-2.0 as well (`LICENSE` at the root of
IntersectMBO/cardano-ledger, IntersectMBO/ouroboros-consensus and IntersectMBO/cardano-base). No code from it was
copied; `node_arith.py` is a new implementation of the same steps.

## Licence

Apache-2.0, see `LICENSE`.
