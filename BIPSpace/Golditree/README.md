# Golditree research

Independent BIPSpace work on the December 2026 Golditree proposal. Immutable draft baseline: [source_pins.json](source_pins.json).

| Campaign | Evidence |
|---|---|
| GOLD-01 | [Schedule and framing mathematics](REPORT.md) |
| GOLD-02 | [Public signature fixtures, lifecycle and arithmetic](REPORT02.md) |
| GOLD-03 | [Settlement size profile](REPORT03.md) |
| GOLD-04 | [Native public timing and resource ceiling](REPORT04.md) |
| GOLD-05 | [Comparative native timing](REPORT05.md) |
| GOLD-06 | [Complete RFC9496 reference fixture suite](REPORT06.md) |
| GOLD-07 | [Independent library and Lean CI evidence](REPORT07.md), [receipt](receipt07.json) |
| GOLD-08 | [Nine Lean declarations and native qualification harness](REPORT08.md) |
| GOLD-09 | [Successful native conformance, timing and locked replay](REPORT09.md), [receipt](receipt09.json) |
| GOLD-10 | [Locked cross-hardware replication and BIPSpace review](REPORT10.md), [receipt](receipt10.json), [gate ledger](gate_ledger10.json) |

From repository root, run `node BIPSpace/Golditree/replay07.mjs` for archived timing statistics and finite arithmetic checks. Run `node BIPSpace/Golditree/replay10.mjs` for the locked native cross-hardware archive. The original schedule model is `gold01.mjs`. See each report for qualifications and limitations.

Full consensus, cryptographic, application and deployment qualification remain open. No live Bitcoin or signing integration is part of this work.
