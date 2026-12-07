# SPIRAL-NET-01 Execution Report (2026-12-07)

- **Pinned source commit:** `905aa553e3fbb167928cbb20365909cb0f77136b` (`origin/research/spiral-net-01`)
- **Run branch:** `research/spiral-net-01-run`
- **Environment:** Linux WSL2 Ubuntu 24.04 (`x86_64`, 20 CPU cores, 19 GiB RAM, CPU-only)
- **Production status:** `disabled` (`public_broadcast_attempted: false`, `public_experimental_activation: false`)
- **Semantics preserved:** Zero modifications to existing prep files, verifier scripts, compiler, proof statements, arithmetic, or consensus rules.

## Lane Verdicts (8 `PASS`, 1 `BLOCKED`, 0 `FAIL`, 0 `NOT_RUN`)

| Lane | Verdict | Summary |
|---|---|---|
| `public_testnet4_observation` | **PASS** | Dual independent stock wallet-disabled observers (`v30.2.0` at height `165,350` [8 peers] and `v31.1.0` at height `165,357` [10 peers], `-prune=4096`) ran verbatim `observe_testnet4.py` and independently confirmed `transaction_reported_in_block` for both archived stock MuSig2 receipts (`162,577` / `fb68d5ff...` at 2,774 & 2,781 confs; `162,584` / `70890635...` at 2,767 & 2,774 confs). Zero wallet access or broadcasts; clean teardown. |
| `public_signet_observation` | **PASS** | Stock wallet-disabled Core `31.1` (`sig-core31`, `-prune=550`, no `-signetchallenge`) synced to tip `334,188 / 334,188` (`ibd=false`, `10` peers), confirming genesis, default BIP325 challenge (`e7ca5a64...`), checkpoints `1`/`100,000`/`200,000`/`300,000`, and live tip `ecc7daa2` Signet coinbase commitment; independent Core `30.2` (`sig-core30`, height `269,721` / `334,184` headers) corroborated genesis, default challenge, `ecc7daa2` commitment, and checkpoints `1`/`100,000`/`200,000`. Clean teardown. |
| `stock_private_signet` | **PASS** | Official SHA-256-verified stock Core `30.2` + `v30.2` `contrib/signet/miner`; fresh custom challenge (`aff0d22a...`), loopback-only peers verified pre/post, `107` blocks agreed across `miner` and `observer`, wallet demo, vanilla adaptor DLC (`weight=612`, `mempool=True`), DLC ownership rollover, and `run_rollover_regtest.py` all passed; clean teardown. |
| `patched_private_signet` | **PASS** | Pinned Core `d0f6d995` + 4 research patches (`signet-core.patch` `0c1e9512...`), `34/34` `test_bitcoin` vectors, `100/100` regtest A/B trials (`55` A/B+CSFS + `19` SHZ-K1 + `26` SHZ-K2, `0` mismatches across `new`/`old-flag`/`old-stock`), default public Signet refusal guard verified, `401` blocks across 3 loopback-only custom-Signet nodes (`miner` + `observer` `/Satoshi:30.0.0/` `-keylessresearch=1` + stock `legacy` `/Satoshi:30.2.0/`) covering K4, C1 (expected legacy fork + restore), K3, arm C, SHZ-K1, and SHZ-K2; clean teardown. |
| `circle_regtest_block` | **PASS** | Upstream `bitcoin-circle-stark` @ `9540164f` + `nightly-2024-11-06` reproduced exact `72` stages, `71` links, `program_manifest_sha256` `9c3b9adc...`, `circle-chain-vectors.json` `3d56ce8d...`, and `223/223` Core interpreter regression (`76` accepted / `147` rejected, exact patch `d6008da9...`). Verbatim `regtest_circle_block.py` against exact 2-patch Core (`c10cbe65...`) rejected the 1-sat-shaved block (`block-script-verify-flag-failed (Invalid Schnorr signature)`), accepted the `74`-tx block (`actual_block_weight: 3,439,221` WU < `4,000,000` WU) in `114.75 ms` wall / `270.0 ms` CPU (`118.12 ms` verbatim), confirmed terminal UTXO `9,280,000` sats, and spent all `71` intermediate outputs + funding. |
| `circle_regtest_restart` | **PASS** | Clean stop/restart (`255.24 ms` wall) of the `74`-tx Circle regtest node preserved tip `5d5b8bd2...` at height `102`, `verifychain(4, 0) == true`, terminal `9,280,000`-sat UTXO, and spent intermediate outputs. |
| `circle_regtest_reorg` | **PASS** | Full single-block `invalidateblock` rolled back height `102 -> 101`, mined a 2-block competing fork (`103`), and reattached cleanly via `reconsiderblock` + invalidating the competing fork. Multi-block split (`funding` at `102`, 24-stage chunks at `103`/`104`/`105`) followed by partial reorg of height `105` restored intermediate stage-47 UTXO (`9,520,000` sats) and re-settled stages `48..71` to alternate recipient `1` (`9,280,000` sats) with `verifychain(4, 0) == true`. |
| `circle_regtest_reindex` | **PASS** | Clean single-chain `-reindex=1` replayed from genesis to height `102` in `214.36 ms` wall / `420.0 ms` CPU (`verifychain(4, 0) == true`, terminal `9,280,000` sats intact). Multi-fork `-reindex=1` (`1240.0 ms` CPU) and `-reindex-chainstate=1` (`254.78 ms` wall / `400.0 ms` CPU) deterministically validated all persisted blocks and retained exactly one valid `9,280,000`-sat terminal payout. |
| `circle_private_signet` | **BLOCKED** | Isolated 3-node custom Signet initialized (`101` blocks agreed, P2MR `root_script` funded at `vout=0`), then unmodified `Private Signet/lab.py:354` (`mine_with` -> `walletprocesspsbt` argv) raised `OSError: [Errno 7] Argument list too long`. Stage 1 alone is `117,817` raw bytes (`235,634` hex chars, `>157 KB` base64 PSBT), exceeding Linux `MAX_ARG_STRLEN` (`131,072` bytes) on both `lab.py:354` and `lab.py:370`. Not a consensus failure; harness fix requires `-stdin`/HTTP RPC in a separate reviewed commit. |

## Gate 0: Preflight, Static Suites, and Binary Identities

- **Static & unit test suites:** `test_observe_testnet4` (`9/9`), `preflight.py` (`9` source pins verified), `spiral-klvm-10` `test_limb_audit` (`5/5`), `Private Signet` static suite (`48/48`: `test_lab` 7, `test_ab` 12, `test_rollover` 6, `test_shz` 15, `test_patch_core_signet` 4, `test_patch_core_csfs` 4), `Keyless-CHECKSIG` `test_reference` (`33/33`), and `verifiers` suite (`137/137`).
- **Pinned sources verified:** Bitcoin Core research base `d0f6d9953a15d7c7111d46dcb76ab2bb18e5dee3`, Core `v30.2` miner tag commit `4d7d5f6b79d4c11c47e7a828d81296918fd11d4d`, Circle-STARK `9540164f243b23e4ca995c153f70ec64744df28a`, `bitcoin-script-dsl` `0.2.0` (`e6f986abd27aebfe76617e4017eb3a390a7fc984`).

| Artifact | Version / Base | SHA-256 |
|---|---|---|
| Stock Core `30.2` tarball | `v30.2.0` | `6aa7bb4feb699c4c6262dd23e4004191f6df7f373b5d5978b5bcdd4bb72f75d8` |
| Stock Core `30.2` `bitcoind` | `/Satoshi:30.2.0/` | `87fc011683f72ce1113add2d2c67085ac7acbba1266a538cccbadb08b6926785` |
| Stock Core `30.2` `bitcoin-cli` | `/Satoshi:30.2.0/` | `2f4a391973d399d47de0c103ea99ed59355f597f6d32884200c00b40a1b8829c` |
| Stock Core `30.2` `bitcoin-util` | `/Satoshi:30.2.0/` | `a68e561b475a76068ed555327559e6f670976463b95e52f5f82537511bfb1087` |
| Core `v30.2` `contrib/signet/miner` | `4d7d5f6b` | `d149511a83d98a096df893e1e9304f60f66a77fb6f01b98b81c389799089914b` |
| Stock Core `31.1` tarball | `v31.1.0` | `b80d9c3e04da78fb6f0569685673418cf686fadba9042d926d13fb87ff503f9e` |
| Stock Core `31.1` `bitcoind` | `/Satoshi:31.1.0/` | `986e63b3c8770f08d0059820ad3dd085d1ab9e1bea23946c243f858a06888a08` |
| Stock Core `31.1` `bitcoin-cli` | `/Satoshi:31.1.0/` | `4e3a0fde23ec768a61cdd193602be937b29b6e8f21bcb614af87a2786bf86034` |
| Patched Core Signet diff (4 patches) | `d0f6d995` | `0c1e9512553e63ab4f985edf9b2fba5ce1c449e4b92a5979b2c811fb5aaae47f` |
| Patched Core Signet `bitcoind` | `/Satoshi:30.0.0/` | `f9b9b557e7d7f78c9f2e4eb92f8a2e964a4a41b7ef885474e83ac1341b62b5ea` |
| Patched Core Circle regtest diff (2 patches) | `d0f6d995` | `e6b3e5dbc5a937cae9dd894dcb148308b9e75cb65af3f7faeb16a0304fb52bc6` |
| Patched Core Circle regtest `bitcoind` | `/Satoshi:30.0.0/` | `c10cbe6599f7f532b4ed544e4e683e6438a69e029c334904bab21a682795a000` |
| Patched Core Circle interp diff (exact replay) | `d0f6d995` | `d6008da9d9cd23186079504aa407b0f9ad4314b1a2763ae60d0fc635a9de58d9` |

## Gate 1: Read-Only Stock Public Testnet4 & Default Public Signet Observations

- **Strict read-only isolation:** No pre-existing live daemon was present (an archived Oct-2026 pruned Windows datadir at height `157,341` was left untouched per Gate 0 rules). All observers ran official SHA-256-verified stock binaries with `-disablewallet=1 -listen=0 -rpcbind=127.0.0.1 -rpcallowip=127.0.0.1` strictly separated in time from Gates 2–4, then stopped and removed cleanly.
- **Testnet4 dual-observer corroboration (`observe_testnet4.py` verbatim):**
  - `t4-core30` (`/Satoshi:30.2.0/`, `cli_sha256: 2f4a3919...`, height `165,350`, `8` peers): `162,577` (`2,774` confs) and `162,584` (`2,767` confs) -> both `transaction_reported_in_block` (`gate1-testnet4-core30.json`).
  - `t4-core31` (`/Satoshi:31.1.0/`, `cli_sha256: 4e3a0fde...`, height `165,357`, `10` peers): `162,577` (`2,781` confs) and `162,584` (`2,774` confs) -> both `transaction_reported_in_block` (`gate1-testnet4-core31.json`).
- **Default public Signet observation:**
  - `sig-core31` (`/Satoshi:31.1.0/`, height `334,188 / 334,188`, `ibd=false`, `10` peers, `gate1-signet-core31.json`) verified genesis `00000008819873e9...`, default BIP325 challenge SHA-256 `e7ca5a64...` (`custom_signetchallenge_passed: false`), checkpoints `1` (`00000086d6b2...`), `100,000` (`000000875310...`), `200,000` (`0000007d60f5...`), and `300,000` (`000000073002...`), plus live tip `334,188` (`0000000fab90...`) coinbase BIP325 `ecc7daa2` Signet commitment.
  - `sig-core30` (`/Satoshi:30.2.0/`, mid-IBD snapshot at height `269,721` / `334,184` headers, `10` peers, `gate1-signet-core30-snapshot.json`) independently corroborated genesis, default challenge, BIP325 `ecc7daa2` commitment, and checkpoints `1`, `100,000`, and `200,000`.

## Circle-STARK 72-Stage Resource, Replay, and DA Measurements

- **Fixture scope:** Upstream 32-row Fibonacci PLONK proof with 8 query groups (`9540164f`). Not M16/Nova or a production payout circuit.
- **Exact archived artifact reproduction:** `program_manifest_sha256` = `9c3b9adc80b339403c0e249797728446a36273607ef312569347deca18fff1a8`; `circle-chain-vectors.json` = `3d56ce8d29a2576142148f3733b29e398ad6794d74f07183d9e055ce309fbfd0`; `circle-chain-core.patch` = `d6008da9d9cd23186079504aa407b0f9ad4314b1a2763ae60d0fc635a9de58d9`.
- **Archived run `43195556843` reconciliation:** Failed on separate branch `origin/research/keyless-regtest-blocks` (`e923fd6`) due to `NotImplementedError` in `test_framework` `CScript` concatenation inside `BIPSpace/Keyless-CHECKSIG/core/regtest_circle_blocks.py`. That script is absent on pinned `905aa553`, whose pure-Python `BIPSpace/Keyless-CHECKSIG/verifiers/regtest_circle_block.py` succeeded verbatim.
- **Resource consumption (actual validated `74`-tx regtest block):**
  - Transitions / links: `72` / `71`
  - Aggregate stage tx weight: `3,437,720` WU (`funding` tx: `553` WU)
  - Actual validated block weight: **`3,439,221` WU** (`3,417,822` bytes total; `7,133` stripped bytes; `3,410,689` witness bytes = `99.79%` witness)
  - Peak total stack (`main + alt`): **`980` items** (stage 0 upstream `max_nb_stack_items` `972` [`stack.len() + altstack.len()` verified in `rust-bitcoin-scriptexec`] + `8` wrapper altstack items; Core limit `1,000`; max initial stack `971`)
  - Validation time: `114.75 ms` wall / `270.0 ms` CPU (`submitblock`; verbatim script `118.12 ms`), `255.24 ms` restart wall, `214.36 ms` wall / `420.0 ms` CPU clean `-reindex=1`, `254.78 ms` wall / `400.0 ms` CPU `-reindex-chainstate=1`.
- **Proof-fragment availability & recovery:**
  - `testmempoolaccept` accepted P2MR funding (`allowed: true`, `139` vbytes) but rejected stage-0 spending (`allowed: false`, `bad-txns-nonstandard-inputs`). Proof fragments therefore cannot relay over standard Bitcoin P2P mempools and require miner-direct inclusion.
  - Because `99.79%` of block bytes are witness data, pruned nodes discard historical proof fragments. Multi-block partial reorg restored the intermediate stage-47 UTXO (`9,520,000` sats), enabling alternate-recipient completion only because off-chain scripts and witness hints were retained. On-chain proof availability and recovery remain open gaps.

## Explicit Limitations and Next Steps

1. No production security, stock-consensus enforcement of research rules, complete compiler theorem, cryptographic soundness, or on-chain M16/Nova verification is claimed.
2. Public Testnet4 `transaction_reported_in_block` confirms independent stock-node active-chain block reporting on two separate Core versions (`v30.2.0` and `v31.1.0`), not a newly generated proof of payment or experimental public spend.
3. `circle_private_signet` remains `BLOCKED` solely on unmodified `Private Signet/lab.py` CLI argv limits (`MAX_ARG_STRLEN = 128 KiB` on `walletprocesspsbt` and `submitblock`), resolvable in a separate reviewed commit switching those calls to `-stdin` / HTTP JSON-RPC.
4. No cookies, private descriptors (`PRIVATE-descriptor-backup.json`), keys, or local host paths are committed. All Gate 1, Gate 2, Gate 3, and Gate 4 daemons were cleanly stopped and the entire disposable WSL2 workspace was removed (`0` running `bitcoind` processes).
