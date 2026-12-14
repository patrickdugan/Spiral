# GOLD-08: native library qualification continuation

Date: 2026-12-15. Parent c5389229c16fa85e49ff0959eb232132419258f3. Status: GOLD-07 CI verified; native library harness prepared, uncompiled at this handoff.

## Prior CI evidence

[Run 49397560788](https://github.com/patrickdugan/Spiral/actions/runs/49397560788) completed successfully. Both public-vectors and lean jobs passed on the checkout merge aa83253521e936a486c4ab38f3370fb6d4187c48. The release digest check passed. All nine arithmetic declarations printed only standard axioms, with no sorryAx:

- 'Golditree.activation_fixed' depends on axioms: [propext, Quot.sound]
- 'Golditree.grace_bounds' depends on axioms: [propext, Classical.choice, Quot.sound]
- 'Golditree.single_item_bound' depends on axioms: [propext, Quot.sound]
- 'Golditree.partition_bound' depends on axioms: [propext, Quot.sound]
- 'Golditree.residue_deviation_numerator' depends on axioms: [propext, Quot.sound]
- 'Golditree07.rounding_bounds' depends on axioms: [propext, Classical.choice, Quot.sound]
- 'Golditree07.rounding_multiple' depends on axioms: [propext, Quot.sound]
- 'Golditree07.list_capacity' depends on axioms: [propext, Quot.sound]
- 'Golditree07.reserved_capacity' depends on axioms: [propext, Quot.sound]

The public fixture job replayed the reference receipt, 262,208 rounding cases, 1,001 capacity cases, the complete 44 distinct RFC9496 Appendix B fixtures using Noble, and two positive signatures per curve. The new CI timing medians were:

| Fixture | BIP340 ms | Decaf448 adapter ms | Ratio |
|---:|---:|---:|---:|
| 1 | 1.589 | 6.445 | 4.055 |
| 2 | 1.629 | 6.417 | 3.939 |

receipt08.json archives the public log-derived data and exact axiom lines. These are historical results for the parent, not measurements of the native harness.

## Native public conformance and cost campaign

The new isolated Rust executable uses the independent CRRL 0.9.0 research library for Decaf448 and secp256k1 0.31.1 with secp256k1-sys 0.11.0 for BIP340 verification. CRRL's group API documents a draft predecessor to RFC9496; the 44 published RFC fixtures are a prerequisite for all timing claims. The pinned source inspection confirmed the group decode, encode, one_way_map, scalar decode/reduction and joint multiplication APIs. See native08/pins.json for source commits. The program has no external input interface and uses only compiled-in fixed public fixtures derived from earlier pinned sources. It performs 48 warmups and 606 measured calls (101 repetitions across two fixtures and three methods), comparing separate group multiplication and public joint multiplication with the native libsecp256k1 wrapper. All actual conformance results and timings remain pending compilation and execution. The benchmark is a research adapter, not a production Golditree verifier or a Bitcoin consensus implementation.

The local container does not have Rust, Cargo or rustup on PATH, and DNS lookups for GitHub and Rust distribution hosts returned no address. The new isolated GitHub workflow provisions Rust 1.88.0, records CPU/toolchain, emits the dependency lockfile/checksums and tests public known answers before timing. Direct versions are fixed; transitive lock and source-to-artifact correspondence still require inspection. No new dependency checksum or native timing has been invented. The first CI run is a qualification attempt; failure is evidence to retain. Source-level API review is not a compile test.

Reproduction on a provisioned Linux host, from native08:

```sh
python3 fixtures.py > public-fixtures.txt
cargo +1.88.0 generate-lockfile
cargo +1.88.0 build --release --locked
./target/release/golditree-native08
```

Full BIP Sieve gates remain open. The nine Lean theorems concern abstract arithmetic. No live transactions, signing, recovery implementation, hostile workload, upstream proposal or production integration is included. The root, BIPSpace, Golditree and workflow-directory AGENTS.md lookups returned 404.
