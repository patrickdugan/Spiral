# SPIRAL-KLVM-09: bounded M31 multiplication

Parent [KLVM-08](https://github.com/patrickdugan/Spiral/tree/e0371cf35dc787ec8cb7557927cc879a4593d2f9/BIPSpace/Keyless-CHECKSIG/formal/spiral-klvm-08) was independently confirmed green in [run 47761762884](https://github.com/patrickdugan/Spiral/actions/runs/47761762884). All 19,518 extension-field cases passed each of the standalone and compiled paths, in addition to 25,479 scalar comparisons. The previous aggregate is 64,515 exact native stack comparisons.

## Source and scope

The locked [M31 gadget](https://github.com/Bitcoin-Wildlife-Sanctuary/rust-bitcoin-m31/blob/551735b3efa7dc79698cb55d9b17149a39b7768e/src/m31.rs#L269-L331) decomposes a 31-bit canonical multiplier, processes one leading bit and fifteen subsequent two-bit windows, and uses twisted table entries and modular doubling. The ordinary [M31 DSL multiplication operator](https://github.com/Bitcoin-Wildlife-Sanctuary/bitcoin-circle-stark/blob/9540164f243b23e4ca995c153f70ec64744df28a/src/dsl/primitives/m31.rs#L83-L105) emits this gadget. The separate table/limb operator is outside the current study. All six source pins and the locked Circle dependency graph are inherited. No edits to upstream code, signatures, proof generation, transaction construction, deployment or network operations.

## Mathematical contract

For p=2^31-1, canonical representatives lie in [0,p); twisted representatives lie in [-p,0). A twisted addition converts the second operand to canonical form, adds and conditionally subtracts p. The proof establishes equivalence to twisting the previous addition result. The canonical digit table consists of 0,a,2a mod p,3a mod p, built with the verified scalar addition contract. Two modular doublings and a digit-table addition implement one Horner update

    r' = (4*r + a*d) mod p

for a radix-4 digit d in {0,1,2,3}. Lean establishes canonical range, modulo equivalence, and the invariant that scanning digits from an initial prefix x and residue r=a*x mod p yields the product of a and the represented prefix modulo p. The proof covers arbitrary digit lists; representation of a particular bitstring by the actual gadget and routing of the table are separate correspondence obligations. The leading bit is treated as a radix-4 digit at initial prefix zero. The reference finite model checks the source-shaped twisted table and every intermediate update against the independent integer product. It is not a bytecode or stack-resource proof.

## Registered execution lanes

The scalar corpus from KLVM-06 is reused: 441 boundary pairs and 8,192 seeded pairs. The new native test invokes the actual multiplication gadget and the ordinary M31Var multiplication compiled from two ProgramInput values. Two distinct host assignments must produce the same compiled bytes; one compiled artifact is then replayed over the corpus. In addition, 21 boundary values and 8,192 seeded multiplier values are checked against the actual bit decomposition gadget, preserving full output order. Standalone tests include an opaque stack suffix; compiled tests omit it because the compiler collects declared outputs and clears the stack. The receipt records complete final stack matches, fragment size and hash, and measured combined-stack peak. No claims about initial protected altstack or universal abort behavior are made.

| Lane | Cases |
|---|---:|
| Standalone multiplication | 8,633 |
| Compiled multiplication | 8,633 |
| Bit decomposition | 8,213 |
| Total new registered | 25,479 |

All prior native lanes are replayed in the locked build. Ten new Lean declarations, five Python tests. The previous 62 declarations and 51 Python tests are replayed. Native success requires a completed receipt. The proof concerns canonical decoded arithmetic and finite code replay, not a mechanized compiler or interpreter, full field-admission enforcement, public statement provenance, Bitcoin Core equivalence, or production soundness. Production stays disabled.
