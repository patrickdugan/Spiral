# SPIRAL-KLVM-07: M31 subtraction and negation

Parent: [KLVM-06](https://github.com/patrickdugan/Spiral/tree/41bd9b00cd09dcd72d15c28b60ef75ee4c007ed6/BIPSpace/Keyless-CHECKSIG/formal/spiral-klvm-06). All three jobs of [run 47758847271](https://github.com/patrickdugan/Spiral/actions/runs/47758847271) were independently confirmed green. Its native addition receipt records 8,633 exact stack matches, six negative controls, an 18-byte generated fragment with SHA256 c7fa0b20bf0d1fb933b76c898bb260f1a0409b82b56190f6dc00cbc04b656ab8, seven counted opcodes, and maximum five combined stack items including the opaque suffix. This is an isolated native Rust interpreter result.

## Scope

Extend the previous mathematical contract and locked native comparison to M31 subtraction and negation. Source: [locked arithmetic crate](https://github.com/Bitcoin-Wildlife-Sanctuary/rust-bitcoin-m31/blob/551735b3efa7dc79698cb55d9b17149a39b7768e/src/m31.rs#L200-L251) and [DSL wrapper](https://github.com/Bitcoin-Wildlife-Sanctuary/bitcoin-circle-stark/blob/9540164f243b23e4ca995c153f70ec64744df28a/src/dsl/primitives/m31.rs). The six source pins are inherited from KLVM-05. No changes to upstream primitives, compiler or interpreter. No signing, transaction construction, cryptographic proof generation, network or funds.

## Arithmetic contract

With p=2^31-1 and canonical inputs in [0,p), subtraction computes d=a-b, then adds p if d<0. The intermediate is within [-p,p] and the result is canonical and equals (a-b) mod p. Negation computes t=p-a and maps t=p to zero. Its intermediate lies in (0,p], and the result is canonical and equals (-a) mod p. Lean imports the actual KLVM-05 module and proves these range, congruence and local stack-effect properties, including insufficient-operand rejection, for the decoded-integer model. These premises do not establish caller-side domain enforcement.

## Registered tests

The independent byte/numeric reference reuses KLVM-05's boundary and seeded pairs, with one negation per seeded pair's first coordinate and all 21 boundary values. It checks complete preserved suffixes and bounded intermediate numeric values. The native test invokes only the actual upstream arithmetic gadgets on these fixtures with the same direct Rust interpreter and locked dependencies as KLVM-06. It verifies final byte arrays and measured combined stack peaks, separately checking the residue by integer arithmetic. Eleven controls exercise strict numeric decoding and insufficient operands. They are not a claim that all noncanonical field values are rejected by the actual gadgets. The native addition regression is also rerun in the same job. A fragment need not have a true or single-element final stack.

| Operation | Boundary | Seeded | Total |
|---|---:|---:|---:|
| Subtraction | 441 | 8192 | 8633 |
| Negation | 21 | 8192 | 8213 |

Eleven new audited Lean declarations and six new Python tests. CI must pass before claiming native results. Universal bytecode equivalence, actual Core execution, complete compiler refinement, proof provenance, production public AIR soundness and activation remain open. The scope is one arithmetic component of the staged proof-verifier review. Production remains disabled.
