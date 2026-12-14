# GOLD-02: independent known answers and lifecycle arithmetic

Status: partial. Baseline GOLD-01 commit 63efe3af28855da9dc58b07df16870c0391a8db0. Same immutable December 2026 upstream proposal; no changes to the six source pins. Python 3.13.5 executed the independent fixture and arithmetic file locally, and V8 executed the abstract lifecycle model. Scope: public fixed cryptographic vectors, ideal arithmetic and isolated abstract states.

## 1. Decaf448 known-answer evidence

Using RFC 9496 sections 5.2, 5.3.1, 5.3.3 and 5.4, and the pinned Schnorr448SF Algorithm V, a short independent affine arithmetic implementation checked both complete published positive signature tuples. All five selected generator multiples (0 through 4), one group-order identity check and three selected invalid group encodings passed. The three invalid encodings represent the three classes in RFC Appendix B.2. Group equivalence uses the quotient equality rule. The public signature checks compute the actual tagged SHA-256 transcript and wide scalar reduction.

This is independent source-derived reference code, not an independently maintained cryptography library. It is variable-time, not hardened, has no signing API, and is limited to fixed public conformance fixtures. The full RFC suites, full malformed-signature suite, production implementations, arbitrary-length and batch conformance, and representative hardware timings remain open. The group-order fixture is not a proof of the group's exact order.

Sources: https://www.rfc-editor.org/rfc/rfc9496.html and https://github.com/BP-WG/bips/blob/f0a434df688dda169b894e5f37ddb7bd65920ae7/bip-schnorr448sf.md . Public fixture values are attributed to those sources.

## 2. Scalar reduction and Lean candidates

For n uniform integer outcomes reduced modulo positive q, write n=kq+r. Each of the first r residues has k+1 preimages, each other residue k. With common denominator nq, absolute deviations have numerators q-r and r, respectively. Summing and dividing by two gives r(q-r)/(nq). The inequality 4r(q-r) ≤ q² follows from (q-2r)² ≥ 0. This is exact for ideal uniform outcomes, independent of the counter-mode hash assumption. All 8,192 pairs n=1..128 and q=1..64 were independently enumerated using exact rational arithmetic, including n<q and r=0.

Gold02.lean contains five draft theorem declarations for the schedule, grace period, per-item capacity, list capacity and weighted deviation numerator. The last is conditional on r≤q and does not prove the residue counting lemma. The list theorem is a lower bound; existence of an optimal partition is given by the GOLD-01 elementary construction. No Lean kernel execution or axiom audit has occurred: no Lean installation was found and a direct GitHub download attempt failed DNS. The file contains no intentional proof placeholders, but syntax and elaboration remain unqualified.

## 3. Incremental settlement fee sensitivity

For a fixed non-witness transaction and existing weight w, an added d witness bytes contributes d WU. The increase in virtual bytes is ceil((w+d)/4)-ceil(w/4), always floor(d/4) or ceil(d/4). All four residues of w modulo 4 were checked for each row. At an illustrative 10 sat/vB:

| Incremental witness WU | vB increment | Fee increment (sat) |
|---:|---:|---:|
| 48 | 12 | 120 |
| 72 | 18 | 180 |
| 1,943 | 485–486 | 4,850–4,860 |
| 1,992 | 498 | 4,980 |
| 4,955 | 1,238–1,239 | 12,380–12,390 |

The first two are isolated signature and signature-plus-explicit-key payload deltas. The remaining three compare freely partitionable 2,000/2,048/5,000-byte hypothetical signature payloads with the 64-byte baseline, using GOLD-01 minimal per-item framing. This holds the shared count prefix and all other transaction components fixed, and assumes that the future verifier permits that partition. Fees are scenario inputs, not mainnet observations. For capital C, isolated overhead f reduces spendable capital to max(C-f,0) when paid from that capital. The directional liquidity conservation theorem is unchanged; fees and delay belong in the settlement accounting.

## 4. Application requirements

| Requirement | Pinned Stage 1 support | Evidence still needed |
|---|---|---|
| Committed script and path | ≤10,000 script bytes, ≤2,048 path bytes | Measured complete workload |
| Initial data elements | ≤520 bytes each, ≤1,000 arguments | Actual serialized profile |
| Ordinary signature checks | Per-input budget 50+witness bytes, 50 or 100 units per nonempty check | Representative native validation cost |
| Hash-signature authentication | Stage 2 roadmap only | Published semantics, parameters, vectors |
| Proof-authenticated disputes and recovery | Unqualified | Independent full workload and authority correspondence |

A script-size or budget check alone cannot establish BitVM/WHIR/Flock compatibility. This campaign does not build a contract, network workflow or live transaction.

## 5. Synthetic stateful lifecycle

Model four abstract consumable slots and two clients with at most one pending reservation each. Reservations are atomically and durably recorded before any publication event. A crash discards the client's pending handle and leaves its allocated slot consumed. Terminal retirement clears pending handles and disables all further events. The abstract state includes a monotonic published history. Exhaustive reachability found 486 states, 1701 transitions and 21330 passed assertion evaluations, including 432 crash edges. Every publication increases the count of distinct published slots exactly once.

These are finite-state properties of an ideal ledger. Atomicity, absence of rollback or cloning, persistence and authorization of retirement are assumed. No cryptographic signing, recovery authentication, replicated storage, concurrency implementation or SPRINGS claim is included. A practical design must account for burned reservations, unavailable durable state and authorized migration separately.

## 6. Review ledger and reproduction

See gate_ledger02.json for evidence and explicit open statuses. All six BIP Sieve gates stay open for complete qualification. The ledger distinguishes draft publication, mainnet activation, and wallet adoption.

Run from repository root:
```sh
python BIPSpace/Golditree/gold02.py
node BIPSpace/Golditree/lifecycle02.mjs
# when Lean is installed:
lean BIPSpace/Golditree/Gold02.lean
```
Use normal Python execution (assertions enabled). Compare output semantically to receipt02.json and lifecycle_receipt02.json. The executed local Python source Git blob is bd911f72c58273e10de8b3ee71f120d60c6be7a8, its exact receipt blob is 62bb6dfb3eba44cde2d84df120571bcfa1d170c7. Verify uploaded blobs against these values. V8 lifecycle output is deterministic. Existing repository CI is not a substitute for these isolated checks.

GOLD-03 should run the actual Lean kernel and record all axioms, obtain full independently maintained Decaf448 library conformance against pinned public vectors, benchmark ordinary public verification, and define a measured fixed application resource profile. Preserve these baseline limitations. No upstream submission or production changes authorized.
