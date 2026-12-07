# SPIRAL-KLVM-06: locked native M31 differential replay

Parent: [KLVM-05 corrected bundle](https://github.com/patrickdugan/Spiral/tree/e47ba92e01f896d656605780302cf54fb023d07f/BIPSpace/Keyless-CHECKSIG/formal/spiral-klvm-05), with both jobs of [run 47758034572](https://github.com/patrickdugan/Spiral/actions/runs/47758034572) independently confirmed successful.

## Objective

Move from the mathematical/source-derived addition contract to execution of the actual generated arithmetic fragment using the exact direct Rust interpreter selected by the pinned Circle-STARK dependency graph. This is a narrow defensive arithmetic test, with no signing, transaction generation, proof material, network activation or real funds. The upstream execution helper uses an empty synthetic transaction context internally. No changes to the upstream gadget or interpreter are made.

## Reproducibility

Circle commit 9540164f243b23e4ca995c153f70ec64744df28a, Cargo.lock Git blob b179f9b80f057731284a0b7284754cc7ba00dd89. The test is copied into the pinned checkout as an integration test. Cargo runs with --locked, nightly-2024-11-06, and the existing assume-op-cat feature. No new dependencies or manifest edits. Test-profile optimization is set to zero to limit CI build cost. The build receipt checks the direct resolved dependency IDs, not merely that a desired version appears somewhere in the dependency graph.

Direct arithmetic crate: 551735b3efa7dc79698cb55d9b17149a39b7768e. Direct interpreter: fac1401b68baa2e3cb48b126ec1a691d28707567. The lock also includes another tagged interpreter revision; it is not the direct interpreter used by the test. The test invokes the pinned upstream arithmetic function and executes its returned fragment with the direct interpreter's default options. [Interpreter source](https://github.com/Bitcoin-Wildlife-Sanctuary/rust-bitcoin-scriptexec/blob/fac1401b68baa2e3cb48b126ec1a691d28707567/src/lib.rs#L1188-L1235).

## Registered checks

Exactly the KLVM-05 441 boundary and 8,192 seeded pairs are regenerated. The inherited source-derived arithmetic model supplies the expected output bytes and peak for each input. The native test independently checks the mathematical modular result, complete execution without error, equality of the entire output stack including the opaque suffix, and the interpreter's measured combined main/alternate stack peak. A fragment's final-stack truth value is not a measure of arithmetic correctness; zero results and preserved multiple stack items are expected. Six negative controls test isolated numeric encoding and insufficient-operand errors under the interpreter's strict default policy.

The native receipt records the generated gadget hash and size, exact corpus hash, matched count, peak stack and interpreter opcode-count bounds, and negative error outcomes. The evidence job replays the 35 baseline Python tests and five corpus tests. The Lean job replays all 41 audited prior declarations. There are no new Lean propositions; this stage tests the implementation bridge.

## Claim gate

A successful native receipt is required before claiming actual execution. A finite differential pass does not establish universal bytecode refinement, actual Bitcoin Core equivalence, caller-side range enforcement, full compiler correctness, public-statement soundness or deployment readiness. Strict decoding is a reference interpreter option, not a statement about every consensus context. The existing proof/authorization and consensus activation lanes stay separate. Production remains disabled.

## Next step

Once the native receipt passes, compare its finite evidence to the same mathematical contract and independently audit what a universal runtime refinement would require. Record concrete unsupported cases rather than generalizing one arithmetic fragment to the full verifier.
