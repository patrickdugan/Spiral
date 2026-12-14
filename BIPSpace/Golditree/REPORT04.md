# GOLD-04: native public verification timing and necessary resource bounds

Date: 2026-12-15. Status: partial qualification. Parent: a153185a80dcab846a9b04718729b5ebfecf0a12.

## Source pins and reproduction

The Golditree draft baseline remains BP-WG/bips f0a434df688dda169b894e5f37ddb7bd65920ae7. Reopened P2ST, LeafScript and Schnorr448SF; their blobs match the GOLD-01 source pins. For the existing proof-workload size figures see Spiral's [verifier research README](https://github.com/patrickdugan/Spiral/blob/a153185a80dcab846a9b04718729b5ebfecf0a12/BIPSpace/Keyless-CHECKSIG/verifiers/README.md) (blob bff35abb9233db82e8b170a2cbe74c51d6876da8). These figures are prior reported values, not freshly measured full proof executions. The local GOLD-02/03 source blobs match their remote pins; the GOLD-03 receipt also matches. Root, BIPSpace and Golditree AGENTS.md lookups at the parent returned 404.

Run on a Linux host with g++, GMP C++ headers and OpenSSL development headers:

```sh
cd BIPSpace/Golditree
g++ -O3 -std=c++17 -Wall -Wextra public_bench04.cpp -lgmpxx -lgmp -lcrypto -o public_bench04
python resource04.py
```

The experiment used GCC 14.2.0, OpenSSL 3.5.5 and Python 3.13.5 on Linux x86_64. It ran with Python assertions enabled. The native program is a public fixed-vector test executable. It exposes no signing, wallet, secret-key, network or transaction interface. The C++ compiler emitted no warnings in the recorded run. Exact locally executed source blobs: public_bench04.cpp 3d6e9f432f023cc36e3f104d59fbbb423ed6fc19, resource04.py 2bf01ee40efc9b88adad6e4e5e9c3e0c58a3f8c8. Receipt blob 89c1d29840b9931bfc18588254788056a06e4c6f. Compare deterministic receipt fields on replay; timings are measurements, not deterministic expectations.

## 1. Native benchmark

The C++ implementation uses GMP arithmetic, homogeneous projective Edwards addition, and OpenSSL SHA256. The previous Python implementation uses affine coordinates. Both positive public Schnorr448 tuples and the generator group-order fixture pass in the native executable; Python public-vector verification passes again. One warm-up per tuple and 21 measured repetitions per tuple per implementation were performed sequentially on the same host. Median timings:

| Fixture | Native ms | Python ms | Python/native ratio |
|---|---:|---:|---:|
| 1 | 2.735316 | 94.443877 | 34.53 |
| 2 | 2.710809 | 96.788237 | 35.70 |

Python replay additionally passes all 16 generator and 21 invalid-encoding fixtures from GOLD-03. These RFC sets have not been run against the new C++ executable. Both the arithmetic representation and language changed; the observed speedup cannot be attributed to either alone. These are public fixed inputs and a variable-time educational verifier using general-purpose arithmetic. Two vectors do not qualify a library or establish consensus correspondence. This does not measure a maintained Decaf448 library, a matched optimized secp256k1 reference, mixed or batch verification, general malformed input handling, or representative full-node workloads. Consequently the proposed 100-unit charge remains uncalibrated. The group-order fixture is not a proof of exact group order.

## 2. A necessary proof-resource ceiling

At the pinned proposal, P2ST bounds a committed script at 10,000 bytes. The path is a separate item; after removing script and path, each initial argument can contain at most 520 bytes. LeafScript limits initial argument count to 1,000.

If k of the argument slots belong to other inputs, the total raw byte capacity of the remaining slots is at most 520(1000-k). This follows by summing the per-item bounds over at most 1000-k slots. The model checks both adjacent integer boundaries for every k from 0 to 1000 (2,002 assertions). It describes storage capacity only, excludes serialization overhead and says nothing about runtime stack usage, allowable opcodes, verification cost or whether any payload representation is accepted. For example, zero reserved slots give a 520,000-byte ceiling; 16 reserved slots give 511,680 bytes.

Source-reported aggregate examples illustrate the distinction between script length and proof payload:

| Profile | Quantity | Reported or illustrative bytes | Necessary size condition |
|---|---|---:|---|
| Four-row educational trace | script | 296 | within script ceiling |
| Reported no-CAT permutation | script | 572,228 | exceeds script ceiling |
| Illustrative 1.1 MB wrapped proof | initial argument payload | 1,100,000 | exceeds raw argument ceiling |

The first is a tiny full-trace research fixture and uses additional authorization semantics in its own model. Passing its size condition is not evidence of LeafScript compatibility. The other two are aggregate screening results for unchanged single-leaf, single-input profiles, not claims of general impossibility. No executable contract or proof verifier was added. The proof-dispute workload gate requires a measured complete authorized application, including witness and execution resources.

## 3. Qualification ledger

G1 remains open: native public positive vectors now have an alternative projective reference, but independently maintained library conformance and RFC B.3 coverage remain outstanding. G2 remains open: the public microbenchmark and exact necessary size ceiling refine the evidence, but production validation costs have not been measured. G3 remains open under the ideal lifecycle assumptions from GOLD-02. G4 and G5 remain open: complete settlement and composition execution are unestablished. G6 remains open: proposal status, no new deployment evidence.

Lean, Lake and Elan remain absent; this campaign could not execute Gold02.lean. No independently maintained Decaf448 library was found in the installed native libraries. Container GitHub DNS lookup returned no address. Next gate: run the existing Lean declarations on an actual kernel, use an independently maintained library for complete public conformance, then compare representative ordinary signature-verification implementations at matched optimization and hardware. Keep production qualification distinct from the fixed public-vector benchmark. No main-branch or upstream changes.
