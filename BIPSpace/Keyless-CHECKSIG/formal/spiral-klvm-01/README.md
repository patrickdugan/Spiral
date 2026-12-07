# SPIRAL-KLVM-01: formal application authorization and evidence boundaries

This research branch starts from Spiral main at c22156ebe1401a40f8e3e1ac1801d1ff4dc6b861. The stock-consensus question remains parked at [Jurassic KLVM-12](https://github.com/patrickdugan/jurassic-bitcoin/tree/9f54aae24cdec802925576b40ac027a022b25fd3/research/jb-klvm-12), whose final hosted CI has been independently confirmed green. The successor work here concerns only Spiral's proposed-consensus references and application correctness. No transaction builder, new Script, signing algorithm, cryptographic search or deployment is added.

## 1. Separate the three existing proof lanes

| Lane | Evidence | What it does not establish |
|---|---|---|
| State-linked Circle-STARK | [Pinned linked Core interpreter receipt](https://github.com/patrickdugan/Spiral/blob/c22156ebe1401a40f8e3e1ac1801d1ff4dc6b861/BIPSpace/Keyless-CHECKSIG/results/circle-linked-core-2026-11-12.json), 72 transitions, 71 links, 223 vectors | General payout application relation, production cryptographic soundness, completed block/reorg/reindex replay |
| IOB fixed approval | [Pinned application branch receipt](https://github.com/patrickdugan/Spiral/blob/c1ff3ca490a37c5b57c4c10c577afcc7f13c95e7/in-and-out-burger/results/keyless-regtest-proven.json), host-verified M16, isolated patched bitcoin-rs regtest payout | On-chain M16/M14 verifier, trustless refill, global claim history |
| Native Nova | [Pinned receipt](https://github.com/patrickdugan/Spiral/blob/c22156ebe1401a40f8e3e1ac1801d1ff4dc6b861/BIPSpace/Keyless-CHECKSIG/results/native-core-nova-2026-11-12.json), actual native compressed header-chain proof verification | Integrated L1 authorization statement |

The IOB branch has not been merged into this branch. Its source and receipt are independently pinned, rather than assuming main already contains the application work. The IOB receipt records a successful local zero-peer run, not a new hosted run. Its approved payout is 948,400 sats, with 2,000 sats mining fee and 950,400 sats reserve. Ten host-side rejection cases and sixteen patched-node rejection cases are reported. Proof validation happens before funding; the funded policy is fixed to the approval. The reference uses NUMS P2TR and retains its stated discrete-log assumption; that differs from the proposed P2MR state-linked route. The journal is a host control, not a consensus claim-history guarantee. The receipt explicitly accepts a separately funded copy of the approval.

The linked Circle interpreter receipt is independently confirmed green in [run 43168685081](https://github.com/patrickdugan/Spiral/actions/runs/43168685081); the [Signet A/B run](https://github.com/patrickdugan/Spiral/actions/runs/45187341988) is also green. The separate branch research/keyless-regtest-blocks at e923fd6de4b22492f147103769ecbad6b4d1bc63 has a [failed block/reorg/reindex CI run](https://github.com/patrickdugan/Spiral/actions/runs/43195556843). Its log ends in the test harness's unsupported CScript concatenation during block assembly. This is a harness failure, not evidence either for or against the remaining block-level verification claim. No historical native experiment was rerun in this package.

## 2. Proof-specific application authorization

Define a semantic Claim with network, policy identity, verifier identity, claim identity, old and new state, recipient, amount and fee. Evidence identifies the actual checked proof and its certified Claim. The core obligation for any concrete interpreter refinement is:

    Accept(e, actual) implies Verified(e.proofId, e.claimed)
                         and Bound(e.claimed, actual).

If proof verification is sound for the application's relation and binding holds for the admitted checked executions, acceptance establishes the application relation for the *actual* claim and that proof. This does not assume global injectivity of a finite hash. The current Lean model represents semantic binding by equality; its cryptographic and implementation justification is still required. Claim fields are logical labels; this is not a canonical wire format or a complete transaction-context specification. The concrete correspondence must separately cover full input/output vectors and execution context.

The host-approval theorem intentionally needs a host-policy soundness premise. A digest pinned after host approval cannot make the host verification itself into consensus proof verification. The full application statement must account for proof identity, authenticated payment, chain selection/finality policy, recipient policy, amount and replay history; these are application and verifier obligations beyond the existing Fibonacci example.

## 3. Staged verifier continuity

The new logical Frame has stage, state, amount, proof context and policy context. StepOK requires the specified stage relation, exact stage progression, exact fee conservation, and preservation of proof and policy contexts. Chain composes those local relations. Lean derives stage count, cumulative fee equality, and preservation of contexts by induction. For a chain from stage zero to a terminal stage n, its length must be n. The terminal frame is a logical verification boundary, not a claim that the terminal payout remains a state-bearing output.

The proof and policy contexts are additional explicit refinement obligations. The existing state-linked source authenticates the stage code and state commitment; this alone does not constitute a new proof here that every accepted composition preserves the intended proof provenance. Demonstrate that the actual upstream verifier's transcript/state commitments imply the required invariant before asserting concrete application soundness. Availability, recovery, reorg handling and activation are separate.

The pinned receipt implies a cumulative fixed fee of 720,000 sats and terminal value 9,280,000 sats. Wrapper overhead is 165,743 aggregate script bytes; the recorded initial stack maximum of 971 leaves 29 items of initial-stack headroom. Aggregate transaction weight 3,437,720 WU does not prove mined-block acceptance or worst-case runtime stack headroom. Those are distinct measurements.

## 4. Replay scope and claim history

The abstract Consume relation requires a fresh claim in one shared authenticated history and appends the claim to that history. Lean proves immediate non-repetition and preservation of prior membership. These are conditional transition properties, not a claim that the current application implements authenticated global history or that chain reorgs cannot change it. A per-reserve spent-input rule and a host journal are different from a verified shared claim-history state. The IOB receipt is explicit about this boundary.

## 5. Next acceptance gate

Prepare a review of the existing state-linked verifier's public statement and proof provenance against the abstract obligations. Identify the upstream verifier state/transcript semantics and compiler invariants that justify each required semantic field; record the exact unproved links. Keep the IOB fixed-approval receipt separate. Review the block-harness failure and resource/availability evidence without assuming production readiness. Do not add another generic information-theory extension. Do not claim actual proof soundness, consensus activation or safe production custody from these lemmas.

## Reproduce

Run `lean Authorization.lean` with Lean 4.19.0 and `python -m unittest test_evidence_audit -v` from this directory. The latter downloads only seven pinned public text files, checks their Git blob identities, and validates historical receipt arithmetic and scope. No native node, proof generation, raw-transaction validation, GPU or live funds. Ten abstract Lean lemmas and seven evidence tests. The CI audit and mathematical statement model are not a mechanized compiler or cryptographic security proof.
