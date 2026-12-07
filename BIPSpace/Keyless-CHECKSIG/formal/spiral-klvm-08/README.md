# SPIRAL-KLVM-08: extension-field additive refinement

Parent [KLVM-07](https://github.com/patrickdugan/Spiral/tree/fde3637f67fac8ffb6ffe0aa49431d29a19e8836/BIPSpace/Keyless-CHECKSIG/formal/spiral-klvm-07) was independently confirmed green in [run 47761115067](https://github.com/patrickdugan/Spiral/actions/runs/47761115067): 25,479 exact native stack matches and 17 isolated negative controls. Subtraction and negation generated 12 and 18 bytes, respectively.

## Scope

The locked upstream sources expose standalone CM31/QM31 additive gadgets and separately implement the corresponding typed DSL operations by composing scalar/extension-coordinate operators. They are distinct executable paths. This study registers both. Source-ledger.json pins the two gadget files and two typed DSL files by exact revision and Git blob. Native dependencies, compiler and toolchain are inherited from KLVM-06/07.

## Mathematics

For the canonical input contract established in KLVM-05/07, addition, subtraction and negation act coordinatewise over M31. Import the actual previous Lean proofs. The new generic fixed-width coordinate theorems establish equality to the modular oracle and canonical output range for every coordinate, including widths two and four. Four local stack contracts express the required exact two/four-coordinate routing with an arbitrary preserved suffix. The actual generated code must establish those routing premises independently. These contracts are abstract and do not mechanize the Rust compiler, Script interpreter, or runtime byte-domain admission.

## Tests

The finite corpus enumerates coordinates over {0,1,p-1}, plus 1,024 independently seeded cases per operation and shape. In total 19,518 cases. The reference checks physical byte order against the KLVM-03 logical layout. Standalone native gadgets must reproduce the full output stack including opaque suffixes. The actual DSL uses ProgramInput allocations, the relevant typed operator, the declared result and Compiler::compile. For each of six operations, the test checks that bytecode generated from two distinct canonical host assignments agrees, freezes one artifact, and executes that artifact on all admitted runtime corpus inputs for that operation. No opaque suffix is supplied to the compiled trace because its output collection clears the main stack. Both paths check exact output bytes; the independent Rust modular oracle checks the logical expected results. Measured peak stack and byte sizes/hashes are recorded separately. The two-assignment bytecode check is finite evidence, not proof of compiler input-independence.

| Operation | Boundary | Seeded | Cases |
|---|---:|---:|---:|
| CM31 add | 81 | 1024 | 1105 |
| CM31 sub | 81 | 1024 | 1105 |
| CM31 neg | 9 | 1024 | 1033 |
| QM31 add | 6561 | 1024 | 7585 |
| QM31 sub | 6561 | 1024 | 7585 |
| QM31 neg | 81 | 1024 | 1105 |

The native job reruns the scalar baseline and successor tests in one locked build. No native success is claimed before CI receipts. Ten new Lean declarations, five new Python tests. The prior 52 audited declarations and 46 tests are replayed. No changes to upstream verifier, gadgets, compiler or consensus. No transaction construction, signatures, proof generation, activation, or funds. Actual Core equivalence, caller-side range enforcement, full compiler correctness, multiplication, proof provenance, AIR soundness and production security remain open. Production remains disabled.
