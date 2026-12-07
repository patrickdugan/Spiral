# SPIRAL-NET-01 Complete Execution Report (2026-12-07 Run 2 — Unblocked Gate 1)

- **Pinned source commit:** `905aa553e3fbb167928cbb20365909cb0f77136b` (`origin/research/spiral-net-01`)
- **Prior blocked-Gate-1 run preserved:** [`runs/2026-12-07/`](../2026-12-07/) (`e931d57af36d6cfefb53ea4c31f9c2cd3f566693`)
- **Run branch:** `research/spiral-net-01-run`
- **Environment:** Linux WSL2 Ubuntu 24.04 (`x86_64`, 20 CPU cores, 19 GiB RAM, CPU-only)
- **Production status:** `disabled` (`public_broadcast_attempted: false`, `public_experimental_activation: false`)
- **Semantics preserved:** Zero edits to verifier, compiler, proof statements, arithmetic, harness, or consensus rules.

## Lane Classification Matrix

| Lane | Verdict | Verified Evidence Summary |
| :--- | :---: | :--- |
| `public_testnet4_observation` | **PASS** | Two distinct fresh read-only stock observers (`Core 30.2.0` unpruned + `Core 31.1.0` pruned `4000M`, `-disablewallet=1`) synced to `165,351 / 165,351` (`10` peers each, identical chainwork `...106709b982dc020fa9fb`). Verbatim `observe_testnet4.py` reported `transaction_reported_in_block` on **both** observers for historical funding (`162,577`, `2,775` confs) and settlement (`162,584`, `2,768` confs). Clean teardown. |
| `public_signet_observation` | **BLOCKED** | Two distinct fresh read-only stock default public Signet observers (`-disablewallet=1`, no `-signetchallenge`, default BIP-325 challenge SHA-256 `e7ca5a64...`, genesis `000000088198...`): `Core 31.1.0` reached `328997/334187` (`caught_up=False`, `10` peers) and `Core 30.2.0` reached `318247/334187` (`caught_up=False`, `10` peers), with 100% agreement on all shared checkpoints (`0..300000+`). Clean teardown. |
| `stock_private_signet` | **PASS** | Official SHA-256-pinned stock Core `30.2.0` + `v30.2` `contrib/signet/miner`; fresh custom challenge (`8df10e2b9758...`), loopback-only peers verified, `107` blocks agreed across `miner` & `observer`, wallet tx, vanilla adaptor DLC (`weight=612`, `mempool=True`), DLC ownership rollover (`former_owner_rejected=True`, `buyer_confirmed=True`), and `run_rollover_regtest.py` passed; clean teardown. |
| `patched_private_signet` | **PASS** | Pinned Core `d0f6d995` + 4 patches (`0c1e9512...`), default Signet refusal guard (`rc=1`), `34/34` `test_bitcoin` vectors, `100/100` regtest A/B trials (`55` A/B+CSFS, `19` SHZ-K1, `26` SHZ-K2, `0` mismatches), `401` custom-Signet blocks across 3 loopback-only nodes (`miner` + `observer` `/Satoshi:30.0.0/` `-keylessresearch=1` + stock `legacy` `/Satoshi:30.2.0/`) covering K4, C1 (expected legacy fork + recovery), K3, arm C, SHZ-K1, and SHZ-K2; clean teardown. |
| `circle_regtest_block` | **PASS** | Pinned Circle-STARK `9540164f` (`72` stages, `71` links, manifest `9c3b9adc...`) passed `223/223` Core interpreter vectors (`76` accepted / `147` rejected, patch `d6008da9...`). Verbatim `regtest_circle_block.py` on 2-patch Core (`c10cbe65...`) rejected the 1-sat-shaved block (`block-script-verify-flag-failed (Invalid Schnorr signature)`), accepted the `74`-tx block (`3,439,221` WU < `4,000,000` WU; `99.79%` witness) in `361.92 ms` (`400.17 ms` wall / `1450.0 ms` CPU in timed lifecycle), confirmed `9,280,000`-sat terminal UTXO, and verified stage-0 mempool rejection (`bad-txns-nonstandard-inputs`) post-funding. |
| `circle_regtest_restart` | **PASS** | Clean restart (`315.86 ms` wall) preserved tip `7a8bc3ab99bc770a...`, `verifychain(4, 0) == true`, terminal `9,280,000`-sat UTXO, and all 71 intermediate outputs spent. |
| `circle_regtest_reorg` | **PASS** | Single-block `invalidateblock` (`102 -> 101`), 2-block competing fork (`103`), and clean `reconsiderblock` reattachment passed. 4-block multi-chunk split (`102..105`) partial reorg at height `105` restored stage-47 UTXO (`9,520,000` sats) and re-settled stages `48..71` to alternate recipient `1` (`9,280,000` sats) with `verifychain(4, 0) == true`. |
| `circle_regtest_reindex` | **PASS** | Clean 4-block `-reindex=1` (`345.6 ms` wall / `850.0 ms` CPU) and `-reindex-chainstate=1` (`341.68 ms` wall / `830.0 ms` CPU) revalidated from genesis with `verifychain(4, 0) == true`. |
| `circle_private_signet` | **BLOCKED** | Unmodified `Private Signet/lab.py:354` (`walletprocesspsbt` argv) and `lab.py:370` (`submitblock` argv) exceed Linux `MAX_ARG_STRLEN` (`131,072` B): Stage 1 alone is `117,817` raw bytes (`235,634` hex chars). Harness CLI limitation, not a consensus failure; requires a separate reviewed commit to pass large PSBTs/blocks via `-stdin` or HTTP JSON-RPC. |

## Sanitized Artifacts (`SHA256SUMS`)

All sanitized receipts and hashes are verified in [`SHA256SUMS`](SHA256SUMS):
- `gate0-preflight.json` (`561d6f50387fd1954c376e1139b00b10e267ca2260645ec9ce67f68eba904a9c`)
- `gate1-public-observers.json` (`4da57f1f2dcb7653e428ce99eb825d6d83c3746859ec6b2ef9464c48933563a4`)
- `gate2-stock-signet.json` (`24e07b750942e06a6fc3c29515afd74950889eb516973cbfe38448b6f3e96c3e`)
- `gate3-patched-signet.json` (`68f47b77ef884955fb9e6f1e855dc1f55f791b7a19649bd584c47a3577b9ccbc`)
- `gate4-circle-regtest-and-signet.json` (`98f351875753df9240577161f0a19fc28011e22ab6359480823f831eaaa61ca2`)
- `receipt.json`
- `REPORT.md`

## Explicit Scope & Limitations

- **No production claim:** `production = disabled`, `public_broadcast_attempted = false`, `public_experimental_activation = false`.
- **No stock enforcement of research rules:** Stock Core `30.2.0` accepted forbidden research spends and forked as expected in Gate 3.
- **Fibonacci PLONK scope:** Circle-STARK fixture is the upstream 32-row Fibonacci PLONK proof (8 query groups), not M16/Nova or a production payout verifier.
- **Data availability & recovery:** `99.79%` of the 74-tx Circle block is witness data (`3,410,689 / 3,417,822` B), standard mempool rejects stage 0 as `bad-txns-nonstandard-inputs`, pruned nodes discard witness bodies, and partial-reorg recovery relies on off-chain retention of stage scripts/hints.
