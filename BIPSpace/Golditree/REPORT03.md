# GOLD-03: public conformance expansion and settlement size baseline

Date: 2026-12-15. Status: partial qualification. Parent: 499dc0ce11f85c79206b045dd3c996c9098cd9f7.

## Reproduction and source evidence

Replayed GOLD-02 from the exact remote Python blob bd911f72c58273e10de8b3ee71f120d60c6be7a8 (verified with git hash-object locally). Its complete deterministic receipt was reproduced. GOLD-03 adds all published public RFC9496 Appendix B.1 generator and B.2 invalid-encoding fixtures, a fixed-profile serialization arithmetic study and a small public verification benchmark. Sources: [RFC9496 Appendix B](https://www.rfc-editor.org/rfc/rfc9496.html#appendix-B), [pinned Schnorr448SF](https://github.com/BP-WG/bips/blob/f0a434df688dda169b894e5f37ddb7bd65920ae7/bip-schnorr448sf.md), [pinned P2ST](https://github.com/BP-WG/bips/blob/f0a434df688dda169b894e5f37ddb7bd65920ae7/bip-p2st.md), and BIP141/341/342 at the BIP repository baseline b34d9f751791d4feb22feff4f2ed00bcac83961b. Public fixture octets in gold03.py come from the RFC; no upstream authorship claim.

Run with assertions enabled:
```sh
python BIPSpace/Golditree/gold02.py
python BIPSpace/Golditree/gold03.py
```
The deterministic conformance and resource_profiles subtrees must match receipt03.json. Timings vary. The executed source Git blob is c4f1c1f0099abce5e695852b4fe1cdb67f8bed95, receipt blob 16eea0da91b92d409e4c8f4b906a421c9e8f0dde. Python 3.13.5 on Linux x86_64; no network used in tests. The root, BIPSpace and Golditree AGENTS.md lookups all returned 404.

## Conformance

All 16 B.1 encodings decoded to the expected quotient group element by successive addition and by direct small-scalar multiplication, using the GOLD-02 educational affine reference. All 21 B.2 encodings were rejected. Seven were noncanonical, seven had the RFC-negative parity, and seven had nonsquare ratio. Length and rejection class were checked explicitly. This does not cover the encode function or B.3 derivation. Two public Schnorr448 known answers passed again; each was then timed seven times after one warmup. Median wall times 79.834 ms and 79.798 ms. The numbers characterize this slow Python reference in this container, not the proposed consensus implementation or a native verifier. They cannot calibrate a 100-unit LeafScript charge. No independently maintained Decaf448 library, Lean, Lake, Elan, Rust or Zig toolchain was found; GitHub DNS resolution failed in the execution environment. The available OpenSSL Ed448 implementation is a different signature scheme. Full library conformance, native verification performance and Lean kernel replay remain blocked.

## Ordinary settlement size profile

A synthetic fixed size profile has one empty-scriptSig input, one output with a 34-byte scriptPubKey, 94 stripped bytes, a two-byte witness marker/flag, one ordinary default-sighash signature, no annex, and one explicit public key in the script for script-path cases. This is arithmetic on byte lengths, with no transaction generation or consensus execution. For depth d (0 through 64), the existing Taproot script path uses a 64-byte signature, 34-byte script and 33+32d byte control block; P2ST uses a 32d byte path, either a 34-byte script and 64-byte signature or a 58-byte script and 112-byte signature. Count and CompactSize prefixes are included, as is final virtual-size rounding. All 65 depths were evaluated.

| Depth | Taproot script vB | P2ST secp256k1 vB | P2ST Decaf448 vB |
|---:|---:|---:|---:|
| 0 | 129 | 120 | 138 |
| 1 | 137 | 128 | 146 |
| 6 | 177 | 168 | 186 |
| 7 | 185 | 176 | 194 |
| 8 | 193 | 185 | 203 |
| 16 | 257 | 249 | 267 |
| 64 | 641 | 633 | 651 |

Taproot key path for the same base is 111 vB. P2ST saves 33 WU against an otherwise matched Taproot script path, except depth 7 where the differing CompactSize thresholds make it 35 WU. The larger signature and embedded key add 72 WU relative to P2ST secp256k1, exactly 18 vB at every depth. Compared with the Taproot script path, Decaf448 P2ST adds 39 WU (37 at depth 7), or 9–10 vB for this fixed base. Against the key path it adds 27 vB at depth 0 and the difference grows with depth. At 10 sat/vB, a matched script-path upgrade costs 90–100 sats per modeled spend; the key-path-to-single-leaf difference costs 270 sats. This arithmetic isolates the onchain fee effect while holding the remaining settlement conditions fixed. It cannot measure the verifier computation or the fee for an actual proof dispute. Spiral's capacity conservation bound is unchanged.

## Evidence ledger

G1 remains open: public decoding/addition fixtures pass, independent production library and encoding/derivation qualification outstanding. G2 remains open: full length accounting for one fixed ordinary profile, but no executed native transaction and no native verifier timing. G3 remains open: prior abstract lifecycle model retains its assumptions. G4 remains open: one economic size profile, no end-to-end settlement implementation. G5 remains open: no proof-dispute or other composition execution. G6 remains open: no new deployment/adoption evidence. GOLD-04 should use an environment with Lean and an independent Decaf448 implementation and record the actual compilation and ordinary public-vector replay before further claims. The proof-verifier workload gate is still open.

No main branch modification, upstream submission, or production deployment was made.
