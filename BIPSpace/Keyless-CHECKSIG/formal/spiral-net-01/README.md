# SPIRAL-NET-01: agent handoff and network-validation gate

Research branch stacked on [KLVM-10](https://github.com/patrickdugan/Spiral/tree/79f9c533ca706d7cf83baad998e47d98a3cb2f9c/BIPSpace/Keyless-CHECKSIG/formal/spiral-klvm-10). KLVM-10's [three CI jobs](https://github.com/patrickdugan/Spiral/actions/runs/47767485179) are verified green. 18,258 new table/ordinary comparisons, no mismatches. This is 108,252 arithmetic comparison executions including prior baseline, not 108,252 distinct test cases or full verifier validation.

This package prepares an operator-owned isolated lab run; it runs no new network tests. Read HANDOFF.md before executing anything. No mainnet, no public experimental spends, no wallet access on observation nodes, no research-rule activation on public Testnet4 or default public Signet. Existing public stock-consensus receipts are separate evidence. Fresh public standard-consensus funding or broadcasts require separate explicit operator approval, dedicated test funds and review; they are excluded here.

## Prior evidence and open gates

- [Private Signet results](https://github.com/patrickdugan/Spiral/blob/79f9c533ca706d7cf83baad998e47d98a3cb2f9c/Private%20Signet/RESULTS.md) and [run 45187341988](https://github.com/patrickdugan/Spiral/actions/runs/45187341988): prior stock and patched custom-Signet regression evidence, including expected validator disagreement under differing rules. This is a local authorized research network.
- [Circle interpreter receipt](https://github.com/patrickdugan/Spiral/blob/79f9c533ca706d7cf83baad998e47d98a3cb2f9c/BIPSpace/Keyless-CHECKSIG/results/circle-linked-core-2026-11-12.json): 72 linked transitions, 71 consecutive links, 223 vectors; no mined-block claim. The historical separate [block/reorg/reindex run 43195556843](https://github.com/patrickdugan/Spiral/actions/runs/43195556843) failed in its test harness. The current main-derived regtest workflow is independently pinned in source-ledger.json. Its result in this new run remains open.
- [Stock Testnet4 historical receipt](https://github.com/patrickdugan/Spiral/blob/5057360238e0149dc723b5bdea0ca5b718c4a26d/experiments/capital-bound/testnet4/evidence/musig01-testnet4.json): funding and settlement at heights 162577 and 162584. The read-only observer checks these exact already-public fixtures on operator-supplied nodes; no new transaction is generated.
- [Separate stock BitVM demos](https://github.com/patrickdugan/Spiral/blob/9d4c586d9876110ec92a9006c1b3284ba08f909a/bitvm-testnet4/README.md): stock signed demonstrations and off-chain Nova/garbling evidence. A receipt anchor is not on-chain Nova verification. Do not merge those feature branches implicitly.

## Resource baseline (isolated arithmetic, not transaction weight)

| Batch | Table script | Mean hint-item bytes | Ordinary script | Table peak |
|---|---:|---:|---:|---:|
| 1 |2544|21.555|1425|530|
| 2 |3179|44.125|2851|541|
| 4 |4448|87.5|5706|563|
| 8 |6986|174.625|11412|607|
|16|12238|350.625|22854|695|
|32|22915|699.75|45727|871|

First tested amortization win at four products; the true crossover between tested sizes is not established. These measurements cannot be extrapolated to 72 verifier stages or to full block resource limits. Keep original fixture bytecode fixed for network replay.

## Files

- HANDOFF.md: ordered agent runbook, hard isolation gates and report acceptance criteria.
- source-ledger.json: exact source pins, known historical fixtures, historical CI classifications and fresh-run gates.
- preflight.py: read-only source identity and historical scope audit.
- observe_testnet4.py: explicit local CLI, binary SHA256 pin, explicit datadir and RPC port; fixed read-only RPC allowlist; checks two archived blocks, distinguishes body-unavailable/header-only evidence, checks active chain again after observation.
- test_observe_testnet4.py: fake RPC regressions plus source pin replay.
- receipt-template.json: machine-readable empty run record.

Run from this directory: `python -m unittest test_observe_testnet4 -v` and `python preflight.py`. The CI job executes only these offline/mock and public-source checks. No daemon or public RPC calls in CI.

The observer script requires an existing operator-owned local stock Testnet4 node, an independently authenticated CLI binary hash and an explicit output path. It does not authenticate the node binary remotely. A reported block membership is a node observation, not a newly verified Merkle proof. For independent corroboration, use two separately controlled stock observers and compare the receipts. On pruned nodes retain header-only status. Public Signet has shared genesis across custom challenges; do not identify public Signet solely from chain and genesis. Use the local private Signet lab for experimental semantics, with a separately recorded custom challenge and isolation evidence.
