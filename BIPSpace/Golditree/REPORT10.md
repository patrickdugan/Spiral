# GOLD-10: locked cross-hardware replay and technical review

Date: 2026-12-15. Parent 9daa9a6749164713f57774dda05a50125ea92c33. Status: public native conformance and locked x86 replication pass. Arm64 and full production qualification remain open.

## 1. Verified locked replay

[Native run 49399108007](https://github.com/patrickdugan/Spiral/actions/runs/49399108007) completed successfully on the research head. The checkout merge ef18574cc25c7cd9b5ec4f10baa336ddbd2830d5 has the same Git tree as that head. The new runner reported AMD EPYC 7763 64-Core Processor. Both SHA-256 checks succeeded, and the locked release build left Cargo.lock unchanged. All 44 RFC9496 Appendix B fixtures and four published positive signature fixtures passed again. [Public and Lean run 49399107896](https://github.com/patrickdugan/Spiral/actions/runs/49399107896) also passed; the log printed all nine theorem dependency lists using only propext, Classical.choice and Quot.sound.

The native code and declared toolchain did not change between GOLD-09 and this replay. Both runs used Rust 1.88.0 and GCC 13.3.0 on x86_64 with the identical fixed public fixture and dependency lock digests. This is a cross-CPU-model replication within one instruction-set architecture. It is not a controlled measurement isolating CPU model from hosted-runner noise.

## 2. Native measurements

The archive contains 606 new timed public verification calls and links the prior 606 calls. The measurements cover two fixed positive public signature tuples per curve, with 101 repeats per fixture/method and eight warmups. Medians in microseconds:

| Reported CPU | Fixture | libsecp256k1 | CRRL separate | CRRL joint | Joint/k1 |
|---|---:|---:|---:|---:|---:|
| Intel(R) Xeon(R) 6975P-C | 1 | 29.155 | 186.033 | 157.846 | 5.414 |
| Intel(R) Xeon(R) 6975P-C | 2 | 29.648 | 186.068 | 156.014 | 5.262 |
| AMD EPYC 7763 64-Core Processor | 1 | 39.975 | 273.201 | 233.055 | 5.830 |
| AMD EPYC 7763 64-Core Processor | 2 | 40.756 | 273.481 | 230.391 | 5.653 |

The joint-multiplication adapter takes 5.26 to 5.83 times the libsecp256k1 median across these four matched fixture comparisons. The separate adapter takes 6.28 to 6.83 times. These are descriptive ranges, not population intervals. The CRRL and libsecp256k1 implementation paths and SHA-256 internals differ. No production charge or safety threshold follows directly from them.

## 3. Consolidated BIPSpace review

The reviewed baseline is still [the six pinned Golditree drafts](https://github.com/BP-WG/bips/tree/f0a434df688dda169b894e5f37ddb7bd65920ae7). In particular, [LeafScript](https://github.com/BP-WG/bips/blob/f0a434df688dda169b894e5f37ddb7bd65920ae7/bip-leafscript.md) proposes charges of 50 and 100 units and explicitly leaves empirical cost calibration for review. Its execution budget is separate from transaction weight. The following evidence can be used in independent review, with the stated scope.

* **Meaning:** The published group vectors now pass in educational Python, Noble and CRRL references. Two Schnorr448 public positive tuples pass in each. The broader signature, script and transaction consensus correspondence remains unqualified.
* **Resources:** The fixed ordinary single-input settlement size study found 9–10 additional vB for Decaf448 P2ST relative to a matched Taproot script-path profile. Across the two native hosts, ordinary positive verification ratios exceed the draft charge ratio of 2. Keep byte accounting and compute calibration as separate evidence. The next independent review should examine the intended maintained node implementations on representative hardware before finalizing the charge. No numeric replacement charge is proposed here.
* **Authority:** A fixed commitment constrains future spending policy. The synthetic stateful lifecycle assumes atomic durable reservations and authorized retirement. It cannot establish SPRINGS recovery or a production wallet migration path.
* **Usefulness:** The settlement fee calculations are conditional on a fixed profile and fee scenario. Spiral's conservation result is unaffected. An executed application with an alternative baseline is still missing.
* **Composition:** The arithmetic resource screening establishes necessary size conditions only. It provides no compatibility verdict for a complete proof dispute, covenant or contract.
* **Deployment:** The fixed-history BIP8 schedule has an arithmetic proof, and the nine Lean declarations are kernel checked. There is no corresponding proof of independent node enforcement or evidence of activation and wallet adoption. Hashgrind remains prospective in this pinned baseline.

The BIP Sieve ledger in gate_ledger10.json records the qualified subchecks and the remaining evidence for each full gate. All six full gates remain open. Treat the review as an internal research note, not a public upstream submission or a claim that the proposal has been accepted.

## 4. Reproduction and continuation

```sh
node BIPSpace/Golditree/replay10.mjs
```

The replay recomputes archived descriptive statistics, verifies the two receipts' shared fixture and dependency lock digests, and checks the actual tracked Cargo.lock SHA-256. The original native receipts remain unchanged. The native workflow now includes both standard Ubuntu x64 and Arm64 runners, using the same pinned sources, fixture digest, lock digest and Rust release. GitHub documents the Arm64 runner label ubuntu-24.04-arm at https://docs.github.com/en/actions/reference/runners/github-hosted-runners . The new workflow has no additional network or signing interface. Its Arm64 result and new x64 result are unmeasured at this handoff; they must be checked independently. The next gate is to archive those runs and separate architecture evidence from timing noise. Full application and consensus implementation qualification remain open. No main branch or upstream submission.

Root, BIPSpace, Golditree, native08 and workflow-directory AGENTS.md lookups returned 404 at the parent.
