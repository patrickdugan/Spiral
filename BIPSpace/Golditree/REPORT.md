# GOLD-01: Golditree initial evidence

**Date:** 2026-12-14. **Status:** initial partial mathematical qualification; draft only. **Evidence:** source pins, exact arithmetic, finite abstract schedule replay. No network access is required by the experiment. No transactions, wallet operations, signing, or node integration.

## Baseline and source scope

Golditree proposes a native version-2 hash-committed script tree (P2ST), LeafScript, Schnorr over Decaf448, bundled activation with BIP54, and two wallet-layer documents. Hashgrind is a contemplated follow-on; its signature profiles and activation are not frozen by this baseline. Read the [six draft files at the announcement commit](https://github.com/BP-WG/bips/tree/f0a434df688dda169b894e5f37ddb7bd65920ae7) and the [BIP8 reference](https://github.com/bitcoin/bips/blob/b34d9f751791d4feb22feff4f2ed00bcac83961b/bip-0008.mediawiki). File blob identities are in source_pins.json. This campaign belongs to Spiral's BIPSpace and uses the six review gates in [The BIP Sieve](../The-BIP-Sieve/paper.md). It is independent research, not an upstream submission or endorsement.

## 1. Height-based activation

Let W=2016, start height H, timeout H+13W, and minimum activation H+26W. Mainnet start H remains TBD. The threshold is 1916, or 95.039683% of a period. For the first qualifying period j (1-indexed), LOCKED_IN begins at H+jW. Threshold is checked before timeout, including at j=13. The activation rule yields max(H+(j+1)W,H+26W)=H+26W for every 1<=j<=13. Thus the grace is (26-j)W, or 26,208 to 50,400 blocks. Without a qualifying period, FAILED begins at H+13W. This is a theorem for a fixed ancestor history and these aligned parameters, not a guarantee of real-world readiness, economic adoption, or identical wall-clock dates.

The independent closed-form prediction and boundary transition model agree for all 8,192 threshold-level patterns using 1915/1916 counts, and all 2,017 possible first-period counts with subsequent periods below threshold. Exactly 8,191 patterns reach ACTIVE and one reaches FAILED; this is combinatorial coverage, not a probability forecast. The state model omits block parsing, reorg implementation, version-bit extraction, test networks and node behavior. BIP8's threshold-before-timeout and minimum activation semantics were checked against the pinned reference.

## 2. Witness framing and ordinary signing costs

P2ST retains the 32-byte root, limits the script to 10,000 bytes, the Merkle path to 2,048 bytes and initial argument items to 520 bytes. A 64-byte signature and a 112-byte signature differ by 48 raw witness bytes. Including one explicitly carried public key in the comparison changes the payload delta to 72 bytes (32 vs 56 byte key). Placement of keys, sighash suffixes, script bytes, Merkle paths, count fields and the full transaction are separate.

For hypothetical payloads split freely into nonempty items no longer than 520 bytes, the following exact accounting uses CompactSize length prefixes. It compares minimum item count (largest-item-first packing) with minimum prefix bytes; neither establishes an allowed Stage 2 signature encoding.

| Payload B | Minimum items | Largest-item-first prefix B | Minimum prefix B | Items at minimum prefix | Payload + minimum prefixes B |
|---:|---:|---:|---:|---:|---:|
| 64 | 1 | 1 | 1 | 1 | 65 |
| 65 | 1 | 1 | 1 | 1 | 66 |
| 112 | 1 | 1 | 1 | 1 | 113 |
| 113 | 1 | 1 | 1 | 1 | 114 |
| 293 | 1 | 3 | 2 | 2 | 295 |
| 338 | 1 | 3 | 2 | 2 | 340 |
| 2000 | 4 | 12 | 8 | 8 | 2008 |
| 2048 | 4 | 12 | 9 | 9 | 2057 |
| 5000 | 10 | 30 | 20 | 20 | 5020 |
| 5120 | 10 | 30 | 21 | 21 | 5141 |

Proof: a one-byte prefix carries at most 252 bytes, and a three-byte prefix carries at most 520 <= 3*252 bytes. Every partition therefore uses at least ceil(n/252) prefix bytes. Partitioning into items of at most 252 bytes attains that lower bound; the dynamic program checks it and minimizes item count among equal-cost partitions. For these rows the separate count prefix would be one byte for a standalone list, and in a real witness it is shared with other elements. 2,000 and 2,048 bytes are distinct examples for the approximately 2 KB Stage 2 target. The 293/338-byte rows are illustrative sizes for compact stateful signatures, not claims about SPRINGS. 5,000/5,120 are larger hypothetical profiles. No signature implementation or validation-cost claim follows. For Spiral's liquidity model, these raw witness-byte differences can parameterize a future fee-reserve sensitivity calculation with the same capital and settlement delay; complete transaction weights must be measured before quoting cost savings.

## 3. Decaf448 and security accounting

The draft group order is approximately 2^446, hence the generic classical square-root group-work estimate is approximately 2^223. A SHA-256 commitment has distinct ideal collision and preimage security notions. A four-block challenge expansion changes the output width and reduction bias; it does not constitute a proof of the entire signature scheme's security, nor post-quantum security. Curve448 remains an elliptic-curve system subject to the quantum discrete-logarithm problem. Treat the draft's quantum timing assumption as scenario input, not evidence.

For an ideal uniform 896-bit integer X, with N=2^896 and group order q, write N=kq+r. Exactly r residues have k+1 preimages and q-r have k preimages. Substituting into total variation gives r(q-r)/(Nq). It is bounded by q/(4N)<2^-452. Exact integer cross-multiplication confirms the draft's bound and places the actual ideal-input value between 2^-453 (inclusive) and 2^-452 (exclusive). This theorem assumes a uniform draw, not an analysis of SHA256 counter expansion. The draft separately requires deterministic individual verification for consensus and distinguishes random-weight batch soundness from computational assumptions for deterministic weights. No cryptographic security theorem or implementation audit is claimed here.

## 4. Migration and application dependencies

A committed tree fixes its spending program under its binding assumption. A future signature verification rule can affect an existing output only to the extent its original committed policy is eligible for that rule. The address family can remain stable while a particular wallet still needs migration. Stage 1 public-key concealment depends on key reuse, external disclosure and the committed policy. Stage 1 by itself leaves the spending-time ECC assumption in place.

Keep the existing architecture comparisons conditional:
- Conventional BitVM and proof systems require a complete accounting of committed program size, witness elements, path depth, verifier cost and recovery semantics before claiming compatibility with LeafScript.
- Q-Proof concerns external standing and legacy ownership evidence; its authority model is distinct from consensus enforcement. EspressoVM-style state management can be evaluated separately from consensus changes.
- For SLINKS/SPRINGS, require published algorithms and parameter sets, signing-state lifecycle evidence, recovery authorization and independent public test vectors before comparing signature economics.
- Preserve the distinction between a protocol's authorization assumptions and Spiral's directional capacity conservation law. A signature primitive can change overhead and recovery delay; by itself it supplies no liquidity.

## 5. BIP Sieve ledger (first pass)

All gates remain open for full qualification. G1 meaning: six drafts pinned, selected mathematical definitions checked; independent implementations outstanding. G2 resources: exact framing; verifier benchmarks and full transaction measurement outstanding. G3 authority: conditional migration lemma; lifecycle and composition proof outstanding. G4 usefulness: no executed application comparison. G5 composition: listed dependencies, no consensus equivalence or BIP54 integration proof. G6 deployment: abstract height arithmetic passes; readiness and independent node validation evidence outstanding. A 95% signaling threshold is not evidence that every signer or validating node implements the rules.

## 6. GOLD-02 continuation gates

1. Build pure mathematical Lean leaves for the fixed-history schedule, prefix lower bound and finite uniform-residue counting lemma. Require a real Lean kernel replay and list axioms; keep formalization distinct from actual consensus semantics.
2. Review RFC9496 canonical-group assumptions and published Schnorr conformance vectors against independently maintained libraries using ordinary known-answer verification. Separate byte encoding, security theorem assumptions and empirical latency.
3. Record abstract application compatibility profiles for ordinary authenticated dispute workloads and fee-reserve sensitivity. Only infer support when the complete requirements fit a published specification.
4. Record stateful signing and recovery invariants for synthetic lifecycle models. Treat Hashgrind as prospective until the precise public specifications exist.
5. Extend the BIP Sieve evidence ledger with separate consensus and wallet adoption milestones, and record changes in upstream versions without replacing this baseline.

## Reproduction

Run `node BIPSpace/Golditree/gold01.mjs` from repository root. Compare JSON semantically with receipt.json. The exact JavaScript function committed here executed successfully in the V8 tool runtime (51,222 assertion evaluations). Node CLI and Lean are not available in that runtime; standalone Node replay, existing repository CI and Lean verification were not run. The model uses only standard JS and BigInt. The root and BIPSpace AGENTS.md lookups returned 404. New files are isolated in BIPSpace/Golditree; no existing file or manuscript was altered.
