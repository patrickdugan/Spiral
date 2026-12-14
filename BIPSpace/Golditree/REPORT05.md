# GOLD-05: comparative public verification timing

Date: 2026-12-15. Status: partial qualification. Parent: f5df6d3a5739aa3be53373388e05a2d7bc9d48cb. Focus: ordinary signature verification cost and the proposed LeafScript charge. No production changes.

## Sources and experimental method

Pinned public BIP340 CSV rows 0 and 1, with only public keys, messages and signatures copied: [bitcoin/bips test-vectors.csv](https://github.com/bitcoin/bips/blob/b34d9f751791d4feb22feff4f2ed00bcac83961b/bip-0340/test-vectors.csv), blob 672339129a844a060591bb22f444158ff45438ed. Decaf448 fixtures and code are the exact GOLD-04 reference (public_bench04.cpp blob 3d6e9f432f023cc36e3f104d59fbbb423ed6fc19). [LeafScript draft](https://github.com/BP-WG/bips/blob/f0a434df688dda169b894e5f37ddb7bd65920ae7/bip-leafscript.md), blob b951490480902225a865b700b78fc67902bfc650, explicitly calls for comparative benchmarking before finalizing the charge.

Three native paths share the same compiled executable and SHA256 backend: (1) GMP Jacobian projective secp256k1, two scalar multiplications; (2) previous GMP homogeneous projective Decaf448, two scalar multiplications; (3) OpenSSL named-curve secp256k1, joint multiplication, using a reused group and BN context. Parsing and challenge hashing are included; immutable fixture construction and context setup are outside timing. The first two use generic double-and-add; secp256k1 has a dedicated doubling routine whereas the inherited Decaf448 path calls its addition routine for doubling. They are comparable reference arithmetic, not equally tuned implementations. OpenSSL is an additional contextual baseline, not a matched production-library comparison.

Both runs use two public fixtures per curve, two group-order identity checks per run, one warmup per method/fixture and 31 measured repetitions per method/fixture, with rotated ordering. All positive checks completed in both runs. There are 186 measured calls per run, 372 total, plus 12 warmups and four group-order checks. These are repeated timings of four public signatures, not 372 independent signatures. Wall-clock time in a shared container includes scheduling noise. No signing, key recovery, network operations, transaction construction or adversarial workload is included.

## Results

| Run | Fixture | GMP secp256k1 ms | GMP Decaf448 ms | OpenSSL secp256k1 ms | GMP 448/k1 | 448/OpenSSL k1 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 0.833771 | 2.724417 | 0.343846 | 3.268 | 7.923 |
| 1 | 2 | 0.833490 | 2.754453 | 0.341342 | 3.305 | 8.069 |
| 2 | 1 | 0.931007 | 3.151948 | 0.364677 | 3.386 | 8.643 |
| 2 | 2 | 0.968813 | 3.244277 | 0.391928 | 3.349 | 8.278 |

The matched-backend reference comparison gives median ratios 3.268–3.386 across the two runs and fixtures. Relative to the OpenSSL baseline the ratios are 7.923–8.643, with a different group algorithm and backend. The second run had more wall-time variation. The data provide no statistical population estimate across messages or hardware.

## Interpretation for Golditree

The draft charges 100 budget units for a nonempty Decaf448 signature check and 50 for secp256k1. The 2x charge ratio is smaller than the reference median time ratio on this host. This is a useful qualification warning: the draft's cost calibration remains open. It does not demonstrate the ratio of optimized consensus implementations, nor establish a safe alternative numeric charge. The proposed charge is a per-input resource control distinct from transaction weight. Benchmarking must retain that distinction.

Before choosing a charge, use maintained Decaf448 and libsecp256k1 libraries with comparable build flags and representative hardware; obtain independent public conformance, isolate initialization, parsing and verification, collect mixed and batch performance for the intended semantics, and reproduce ordinary full-node validation. Record CPU model, compiler, library revisions and uncertainty. Individual verification is still required by the pinned draft. This campaign gives no batch acceptance or native consensus qualification.

## Reproduction

Linux x86_64 shared container, AMD EPYC 9V74, GCC 14.2.0, GMP Debian package 2:6.3.0+dfsg-3, OpenSSL 3.5.5. Both runs were pinned to logical CPU 0 (available CPUs 0–4; cgroup CPU quota four cores). Compile from this directory:

```sh
g++ -std=c++17 -O3 -Wall -Wextra -Wno-return-type bench05.cpp -lgmpxx -lgmp -lcrypto -o bench05
taskset -c 0 ./bench05
```

The warning suppression is needed because the included GOLD-04 main is macro-renamed to an ordinary unused function; it is never called. The actual new main uses the normal implicit return. Public fixture verification is checked by exceptions rather than optimized-away assertions. The program has no input interface. Raw timing receipts are receipt05.json and replay05.json. The observed Git blob IDs from the local run are bench05.cpp 58b5476ea9a301c746edf66d87d9b868586f5341, receipt05.json 370eeac7da4c067848c79f8680e075ddb2c4690e, replay05.json c39640792b1e5e322dc20d5f5ecad53c566b0cc6. Timing numbers are not expected to repeat exactly.

## Remaining gates

G2 resource evidence improved for ordinary public verification; full calibration remains open, as do all other complete BIP Sieve gates. Lean, Lake, Elan, Rust and Zig executables were not found on PATH; GitHub DNS returned no address. No independently maintained Decaf448 or libsecp256k1 library was found in the system linker cache; Python coincurve and secp256k1 were unavailable. The source is a variable-time educational fixed-vector benchmark, not a maintained or hardened library. Gold02.lean remains uncompiled. Root, BIPSpace and Golditree AGENTS.md checks returned 404. No native node or live network tests were attempted. GOLD-06 should run the missing toolchain and independent-library public-vector qualification on a provisioned host, preserving these two reference runs as a baseline. No upstream submission or main-branch changes.
