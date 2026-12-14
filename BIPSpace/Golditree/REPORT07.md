# GOLD-07: independent CI qualification

Date: 2026-12-15. Parent a57a3308fe9611d69e56395ca471d932b154f17f. The historical GOLD-06 public conformance and five arithmetic declarations are now qualified by CI. Wider production and application gates remain open.

## Independent replay

[Run 49395092150](https://github.com/patrickdugan/Spiral/actions/runs/49395092150) completed successfully on 2026-12-14 UTC (2026-12-15 in Asia/Manila). Both jobs passed. Checkout used merge commit 5a53c81e0ec471c1d6c6937c1d7aba3838d11a08 with the tested research head as a parent. All seven input blob identities match at the head and merge. The CI Python receipt diff passed and the extracted log JSON matches receipt06.json. The official Lean archive digest check passed.

| Public check | CI result |
|---|---:|
| Reference RFC9496 Appendix B | 44/44 distinct fixtures |
| Noble generator and canonical encoding | 16/16 |
| Noble invalid encoding rejection | 21/21 |
| Noble element derivation | 7/7 |
| Golditree public Schnorr448 via Noble adapter | 2/2 |
| Noble BIP340 public signatures | 2/2 |
| Existing Lean declarations | 5/5 |

The archive receipt07.json preserves the extracted public output, all 124 timing samples, both job IDs, input blobs and environment versions. It is an archive of the actual historical run, not a new library execution in the analysis runtime.

## Lean

The actual kernel ran Lean 4.34.1, commit 5045d0056413266e57c625dcd7c365b10e377c52. Unique printed axiom lines:

- 'Golditree.activation_fixed' depends on axioms: [propext, Quot.sound]
- 'Golditree.grace_bounds' depends on axioms: [propext, Classical.choice, Quot.sound]
- 'Golditree.single_item_bound' depends on axioms: [propext, Quot.sound]
- 'Golditree.partition_bound' depends on axioms: [propext, Quot.sound]
- 'Golditree.residue_deviation_numerator' depends on axioms: [propext, Quot.sound]

No sorryAx or additional axioms were reported. These arithmetic theorems do not establish Bitcoin consensus correspondence or signature security.

## Independent timing

Noble curves and hashes 2.0.0 were installed on the Ubuntu runner with Node 22.16.0. Two fixed positive public fixtures per method were timed 31 times each. Descriptive medians and quartiles (sorted indices 7 and 23, zero-based):

| Fixture | BIP340 ms (Q1–Q3) | Decaf448 adapter ms (Q1–Q3) | Ratio |
|---:|---:|---:|---:|
| 1 | 1.235 (1.175–1.347) | 5.071 (4.991–5.125) | 4.107 |
| 2 | 1.262 (1.221–1.316) | 5.063 (4.986–5.125) | 4.013 |

The ratios exceed the proposed 2x charge ratio, consistent with the prior reference measurements. This is a same-library JavaScript comparison with distinct verification and hash paths, on a different host from the GMP experiment. It is not a matched optimized native benchmark or a basis for choosing a production charge. The npm versions are recorded, but the package tarball integrity and source-to-package correspondence are not separately pinned. No population or cross-host confidence interval is inferred.

## New arithmetic continuation

Gold07.lean adds four abstract declarations: virtual-size increment bounds, exact multiples of four, initial list capacity, and reserved argument capacity. These are pure arithmetic. Their kernel result must be obtained separately from the historical five. The archived receipt replay checks 262,208 finite rounding cases and 1,001 capacity-accounting cases; these passed in V8 when the archive was created. The updated CI also runs this replay and the new Lean file.

From this directory:

```sh
node replay07.mjs
lean Gold02.lean
lean Gold07.lean
```

## Remaining qualification

The independent RFC public-vector gate and original five Lean declarations pass. Native maintained-library cost calibration, full application measurements, recovery authority, deployment review and production consensus correspondence remain open. All six full BIP Sieve gates remain open. GOLD-08 should seek a pinned maintained native Decaf448/libsecp256k1 ordinary public-vector comparison on representative hosts. No signing, transaction construction, wallet integration or upstream submission.

The root, BIPSpace and Golditree AGENTS.md lookups returned 404 at the parent.
