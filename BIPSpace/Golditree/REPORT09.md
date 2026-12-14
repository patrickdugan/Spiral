# GOLD-09: native public verification results and locked replay

Date: 2026-12-15. Parent: 0446640129ee5d4e1700bdc68b80782f7d77ec18.

## CI evidence

[Native workflow run 49398396941](https://github.com/patrickdugan/Spiral/actions/runs/49398396941) passed compilation, fixed public conformance and timing. The checked-out merge was ad44597eb9d45f309ad17b79c52bd2fcc40d41d7. Its Git tree matches the tested research head (4eedea3af40d9a527cbc776f18f412ccb8d58e18). [Public and Lean workflow 49398396998](https://github.com/patrickdugan/Spiral/actions/runs/49398396998) also completed successfully. The nine previously verified arithmetic declarations remain qualified.

| Native conformance fixture class | Passed |
|---|---:|
| RFC9496 generator multiples and canonical encodings | 16/16 |
| Invalid encodings | 21/21 rejected |
| Element derivation | 7/7 |
| Golditree Schnorr448 positive signatures | 2/2 |
| BIP340 positive signatures | 2/2 |

CRRL 0.9.0 passes the published RFC9496 Appendix B fixtures on this host. This resolves the narrow source-review uncertainty about its draft-era API. The signature adapter is project research code using CRRL group operations, with a separately maintained libsecp256k1 baseline (Rust wrapper 0.31.1; sys 0.11.0).

## Ordinary verification benchmark

Intel Xeon 6975P-C, four logical CPUs reported, x86_64 Ubuntu runner, Rust 1.88.0 release build, GCC 13.3.0. The fixture loop ran eight warmups per method/fixture and 101 timed repetitions, 606 total timed calls. There are only two positive public signature tuples per curve. Times include parsing and challenge computation. Medians in microseconds:

| Fixture | libsecp256k1 | CRRL separate | CRRL joint | Separate ratio | Joint ratio |
|---:|---:|---:|---:|---:|---:|
| 1 | 29.155 | 186.033 | 157.846 | 6.381 | 5.414 |
| 2 | 29.648 | 186.068 | 156.014 | 6.276 | 5.262 |

Joint group multiplication improves the median relative to separate multiplication by 1.179x and 1.193x. The joint adapter is 5.26–5.41x the libsecp256k1 median on this single hosted system. GOLD-05 and GOLD-07/08 measured other implementations and hosts; their ratios must not be pooled with these results. The measurements strengthen the need for independent production cost review of the proposed 2:1 charge. They do not select a replacement consensus charge. This is public fixed-vector timing, not an assessment of a fully hardened implementation or actual node validation. There is no live transaction or signing integration.

## Reproduction evidence

The exact Cargo.lock printed by the successful job was reconstructed from the job log and its SHA-256 independently recomputed. It equals the job's recorded digest:

```
23da6f01522fa99d2713e56e86587991ca0c4cf858c930deb6cdbc1c6e2e7445  Cargo.lock
609b1026a5ad835c7fc62ad0d3ef4b72e1ce5ff1d0df7386c1454d8c50765afe  public-fixtures.txt
```

The lock contains 45 package entries (44 registry checksum entries plus the local package). Cargo's lockfile records the resolved crate versions and checksums, including optional dependencies that were not necessarily built. It does not by itself demonstrate that the packaged artifacts correspond byte-for-byte to the upstream source commits in native08/pins.json. The lock is now tracked and the native workflow uses the locked graph and verifies both digests. The receipt archives all timing samples; its medians and the lock digest can be checked offline:

```sh
node BIPSpace/Golditree/replay09.mjs
```

The updated locked workflow is a new replay gate and is not part of the completed run recorded here. Cross-hardware replication and production cost calibration remain open. Full BIP Sieve gates remain open. The directory-level AGENTS.md checks at the parent returned 404. No changes to main or upstream proposals.
