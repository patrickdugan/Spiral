# SPIRAL-KLVM-10: table-based limb multiplication and amortization

Parent [KLVM-09](https://github.com/patrickdugan/Spiral/tree/f2aa06e0afe915866f0122b7360b6970226d9980/BIPSpace/Keyless-CHECKSIG/formal/spiral-klvm-09), [corrected CI](https://github.com/patrickdugan/Spiral/actions/runs/47763846050) independently confirmed green: 8,633 standalone, 8,633 compiled and 8,213 bit-decomposition matches, bringing the cumulative baseline to 89,994 comparisons. Ordinary compiled M31 multiplication measured 1,425 bytes and 37 stack items.

## Scope

The alternative locked Circle-STARK M31Var multiplication takes a shared TableVar, converts canonical input values to four little-endian base-256 limbs, forms a folded convolution, and reduces to a canonical result. Six pinned files identify the actual wrapper, limb conversion, table construction, lookup and reduction. The table has 513 constant entries T(i)=floor(i²/4). For two unsigned byte values, T(a+b)-T(|a-b|)=ab. The finite audit exhausts all 65,536 byte pairs, checks the ordinary integer convolution and folded reduction for the inherited 8,633 canonical field pairs, and records the observed signed intermediate interval. All runtime fixtures use canonical inputs and honest arithmetic witnesses. This is a bounded arithmetic test, not a soundness audit of arbitrary witnesses.

## Mathematical contract

For p=2^31-1, 256^4=2p+2. The Lean theorem expands the degree-six product polynomial and expresses its difference from the folded degree-three polynomial as an explicit multiple of p. The reduction polynomial evaluates to the packed folded value minus q*p. Conditional on a canonical reduced value, it equals the remainder; the result is unique. The theorem covers arbitrary integer coefficients and a fixed modulus, while actual lookup and bytecode correspondence remain independent obligations. A table-size bound is also formalized. No claims are made about unchecked runtime caller domains or the compiler's universal correctness.

## Locked native benchmark

Reuse the prior locked Circle dependency graph and actual typed DSL operations. The table and ordinary variants both compile the same number of independent input pairs and declared outputs. One TableVar is shared across each table batch. Two distinct canonical assignments per batch size must yield the same compiled bytes; the table fixture hint order must agree with the compiler on both assignments. Run the frozen artifacts against the canonical corpus. For one-product batches use all 8,633 pairs; for sizes 2,4,8,16,32 use eight batches each. In total 8,673 batches and 9,129 products per path. This is 18,258 new product comparisons, with full output-array equality for every batch.

Measure compiled script bytes, the exact script hash, maximum observed total main/altstack items, and serialized hint-item bytes. Since the numeric items are at most four bytes, each hint has one byte of length prefix. The combined script-plus-hint metric excludes transaction framing and the common inputs; it is a local amortization proxy, not block weight. Keep the first-batch setup cost in the table script. No assumed break-even result. The compiled table path retains its actual fixed table and compiler output collection. Resource headroom, complete caller-domain proof, full verifier composition and equivalence to actual Bitcoin Core are open. The native job uses assume-op-cat and is not a no-soft-fork deployment claim.

The original native lanes, 72 Lean declarations and 56 Python tests are replayed. Six new Lean declarations and five tests. No changes to the upstream implementation. No signing, transaction generation, proof generation, activation or funds. Production disabled.
