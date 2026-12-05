# SoftForkLab v0.1

Exploratory CPU-only research on Bitcoin consensus upgrades. Read `STUDY.md` for methods, proofs, observations, and limitations.

## Reproduce the included results

```sh
python -m pip install -r requirements.txt
python build_data.py
python -m unittest -v
python run.py
```

Tested with NumPy 2.3.5 and SciPy 1.17.0. No API or paid compute is required. `results/results.json`, associated CSVs, `run.txt`, and `tests.txt` contain the executed baseline. `data/event_ledger.csv` is a curated ledger of 16 events (not 16 independent forks). `data/signaling_windows.csv` is a transcription of published aggregates, not a collection of raw headers. `data/bip110_sha256d_timestamps.csv` comes from the minority branch operator's history.

## Independent mainnet header replay (prepared, not run here)

Use a trusted Bitcoin Core mainnet node synchronized through at least block 687455. Use its local RPC cookie path (often `~/.bitcoin/.cookie`; platform and datadir dependent):

```sh
python replay_headers.py --cookie "$HOME/.bitcoin/.cookie" --deployment all --write-headers results/mainnet_headers.csv
```

The RPC is read-only. Keep RPC loopback-only unless you have configured a secure connection; cookie authentication does not encrypt a plaintext HTTP connection. The script checks raw 80-byte block headers against reported hashes, their linked parents, and proof of work at the declared targets; the local node supplies the active chain and historical difficulty validation. It counts only versionbits headers with the correct top-bit mask. It stops with an error on mismatched published counts or integrity checks. It does not fully implement the MTP/state-machine replay and does not fetch the minority branch. No keys or private credentials are in this package.

## Next research gates

1. Replay mainnet counts with an independently controlled node; snapshot references and anchor hashes.
2. Obtain and verify BIP110 archived branch headers, reconstruct exact cumulative work and record observation times separately from block timestamps.
3. Recover BIP66 stale-branch records and 2013 incident chronology. Separate actual validation evidence from declarations.
4. Add pool-level policy epochs, economic acceptance observations, and a stateful discrete-event simulator; hold out at least one historical episode.
5. Mechanize deployment-state and compatibility lemmas; check all probabilistic claims against explicit model assumptions.

The provided study does not identify causal effects, establish novelty, predict a future fork, or assert that the minority-chain rate interval is a robust hashrate measurement.

## v0.2 extension (2026-12-04)

Read `STUDY_V2.md` alongside the original `STUDY.md`. The original package is retained; these new results extend it. Execute:

```sh
python -m unittest -v
python run_economic.py
python archive_analysis.py
```

- `economic.py`: deterministic adaptive allocation, first-forbidden-candidate distribution, nonstationary work-hitting DP, stage convolution, and policy evaluator.
- `run_economic.py`: exact-to-floating-point evaluation of 7 synthetic scenarios × 9 policies, a 48-setting loss grid and work margins 0/1/6. CSVs include all parameters and results; `economic_run.txt` is the executed run.
- `test_economic.py`: additional probability conservation, path enumeration, edge and comparative tests.
- `archive_analysis.py`, `data/bip110_archive_*.csv`: separate published BIP110 archive counts, no raw headers, with explicit caveats.
- `results/risk_thresholds.csv`: required signaling rate at stated risk tolerances under iid candidate assumptions.

These models are conditional research experiments and are not exact BIP state machines or historically fitted predictions. No network, paid inference or GPU is needed. Exact raw-header and historical economic calibration remain future gates. `SHA256SUMS` includes all files except itself and transient Python cache files.
