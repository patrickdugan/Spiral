# SPIRAL-KLVM-03: typed representation and public-statement refinement gate

Parent: [SPIRAL-KLVM-02](https://github.com/patrickdugan/Spiral/tree/2c3321c331d4b569cde3d06e7e9aed9991b60c75/BIPSpace/Keyless-CHECKSIG/formal/spiral-klvm-02). Both [CI jobs](https://github.com/patrickdugan/Spiral/actions/runs/47744886270) independently confirmed green. This package is a defensive static source audit and abstract Lean specification. It makes no changes to the actual verifier, compiler, Script, signing, transaction construction or deployment.

## 1. The pinned typed coordinate interface

The actual upstream M31Var has one BVar coordinate and allocates a native numeric Element. CM31Var allocates the imaginary coordinate followed by the real coordinate. QM31Var allocates the second CM31 half followed by the first. In the BVar interface their coordinate lists are:

| Type | Native logical order | BVar coordinate order |
|---|---|---|
| M31 | x | x |
| CM31 | (r,i) | i,r |
| QM31 | ((ar,ai),(br,bi)) | bi,br,ai,ar |

Sources: [M31](https://github.com/Bitcoin-Wildlife-Sanctuary/bitcoin-circle-stark/blob/9540164f243b23e4ca995c153f70ec64744df28a/src/dsl/primitives/m31.rs#L14-L52), [CM31](https://github.com/Bitcoin-Wildlife-Sanctuary/bitcoin-circle-stark/blob/9540164f243b23e4ca995c153f70ec64744df28a/src/dsl/primitives/cm31.rs#L13-L50), [QM31](https://github.com/Bitcoin-Wildlife-Sanctuary/bitcoin-circle-stark/blob/9540164f243b23e4ca995c153f70ec64744df28a/src/dsl/primitives/qm31.rs#L20-L72). The audit checks exact ordered variable lists in those files, with their Git blob identities. This is the BVar list order, not a claim that it is the entire runtime stack or a complete byte serialization specification.

The new Lean representation uses Fin(2^31-1) coordinates, the two extension shapes, an exact-width coordinate reader, and a checked logical nonnegative integer admission predicate. It proves layout width, readback and injectivity for each *fixed shape*, and the admitted integer range. The finite CPU audit independently enumerates 93 representative logical tuples over {0,1,p-1}. Neither the logical model nor its field-range predicate is a Script byte parser.

Actual refinement requires that every admitted runtime byte string decode to the intended typed coordinate with the required range and representation, and that emitted primitive operations preserve their intended arithmetic, constraints and abort semantics. The source's host allocations alone cannot establish those properties for arbitrary runtime evidence. No runtime decoding or arithmetic theorem is claimed here.

## 2. Compiler obligations grounded in the DSL

[ConstraintSystem allocation](https://github.com/Bitcoin-Wildlife-Sanctuary/dsl/blob/e6f986abd27aebfe76617e4017eb3a390a7fc984/src/constraint_system.rs#L124-L171) distinguishes program inputs, constants, hints and function outputs. [BVar equality](https://github.com/Bitcoin-Wildlife-Sanctuary/dsl/blob/e6f986abd27aebfe76617e4017eb3a390a7fc984/src/bvar.rs#L27-L38) compares the native values during constraint generation and emits comparisons for the corresponding coordinate pairs. [Compiler](https://github.com/Bitcoin-Wildlife-Sanctuary/dsl/blob/e6f986abd27aebfe76617e4017eb3a390a7fc984/src/compiler.rs#L67-L179) uses the trace, relative stack positions, and declared outputs to emit code. [Stack model](https://github.com/Bitcoin-Wildlife-Sanctuary/dsl/blob/e6f986abd27aebfe76617e4017eb3a390a7fc984/src/stack.rs#L26-L65) computes positions from the present-entry bitmap and Fenwick tree. [String allocation](https://github.com/Bitcoin-Wildlife-Sanctuary/dsl/blob/e6f986abd27aebfe76617e4017eb3a390a7fc984/src/builtins/str.rs#L37-L79) separates allocation from an explicit length constraint. [Hash conversion](https://github.com/Bitcoin-Wildlife-Sanctuary/dsl/blob/e6f986abd27aebfe76617e4017eb3a390a7fc984/src/builtins/hash.rs#L74-L102) uses the coordinate list and host numeric encoding.

These are source-supported mechanisms, not a mechanized compiler theorem. Required proof layers are:

- Fixed typed arity/order and exact runtime byte decoding, including every required numeric range and width.
- Primitive semantic refinement for the actual emitted code, including rejection and resource bounds.
- Stack-layout invariant across declared allocations, generated operations, and output collection; no loss of required checks when code is generated from a native fixture.
- Typed value encoding and the complete access-log closure correspondence from KLVM-02.
- Exact application statement binding to the accepted proof and actual transaction, as in KLVM-01.

The first logical coordinate layout layer is partially discharged. The byte-level, arithmetic, compiler, LDM and transaction correspondences remain open. The audit does not infer a concrete vulnerability from the absence of a refinement proof.

## 3. Specify the public boundary independently

The [pinned native STWO PLONK example](https://github.com/Bitcoin-Wildlife-Sanctuary/stwo/blob/d4c18cb8c5ea823312b097bc620e99e4da8f864b/crates/prover/src/examples/plonk/mod.rs#L320-L358) contains a TODO to create the AIR independently and check the claimed sum against the boundary instances. The [Circle script stage](https://github.com/Bitcoin-Wildlife-Sanctuary/bitcoin-circle-stark/blob/9540164f243b23e4ca995c153f70ec64744df28a/src/dsl/plonk/part2_fiat_shamir2_and_constraint_num.rs#L149-L152) documents a testing-only unrestrained hint. These are explicit limitations of the example, not a finding that the general STWO proof system is broken.

A production-grade statement would identify the reviewed circuit/AIR, verifier parameters, complete public inputs and outputs, and the actual application claim. The boundary relation must be independently specified as a predicate of that statement and the verifier's boundary value. A correct proof-system theorem must justify the desired application relation for the exact checked proof under that boundary predicate. No formula for the real claimed sum is asserted without its proof.

The new Statement model imports the actual KLVM-01 Claim. It separates verification of the proof and the independently specified public boundary relation, and proves the application conclusion under the explicit proof-soundness and exact semantic binding hypotheses. This is a specification-level requirement; no real verifier implementation is changed. For any projected public statement, a second theorem characterizes sound transfer exactly by closure of the desired relation on projection fibers. In particular, omitting a semantic field is justified only if the permitted relation is invariant over the omitted information in the admitted domain. Full transaction context and proof provenance still require their own verified mapping.

## 4. Decision and reproducibility

Maintain the original staged Circle fixture as an experimental reference. The next review should establish the actual public relation and the complete typed primitive/byte decoding obligations, with an independently reviewed proof-system theorem. Do not count successful historical fixture vectors as a proof of any of those obligations. The IOB host-approval and off-chain Nova tracks remain separate. No historical native test was rerun. Production remains disabled.

Run the Python suite from this directory: `python -m unittest test_typed_audit -v`. It checks twelve pinned public source files, exact ordered layouts, representative logical values, and scope guards. Compile the pinned KLVM-01 Authorization module before running TypedStatement.lean, as in the CI workflow. Seven new Lean declarations and seven new Python tests; all 15 earlier Lean declarations and 14 evidence tests are replayed.
