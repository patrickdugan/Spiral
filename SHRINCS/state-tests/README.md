# SHRINCS signer-state tests

These tests put a single-host test fixture around the [BIP 363 Python reference implementation](https://github.com/SHRINCS/shrincs-bip/blob/72c56c18557e030ac49fe7ade8ba054685540d03/impl/shrincs.py). The reference signs and verifies. The fixture serializes requests, commits counters and controls recovery. The [state rules](https://github.com/SHRINCS/shrincs-bip/blob/72c56c18557e030ac49fe7ade8ba054685540d03/SHRINCS.md#on-managing-state) assign those duties to the caller.

**Use only as an experiment.** The runner creates new disposable keys and a private temporary directory. It does not accept a seed, connect to a wallet or broadcast transactions. The [recorded results](results.json) include test counters, source digests and environment information. They contain no key material or signatures.

## Reproduce the experiments

Run from this directory on Linux with Python 3.11 or later, a local filesystem supporting directory locks and the standard library. Keep Python assertions enabled.

```sh
python3 -B run.py --output /tmp/shrincs-run.json
```

By default the runner downloads the exact revision linked above and checks its SHA-256 digest before loading the code. To run offline, supply that revision's unmodified file.

```sh
python3 -B run.py --reference /path/to/shrincs-bip/impl/shrincs.py --output /tmp/shrincs-run.json
```

The runner exits unsuccessfully on a failed check and writes the JSON file only after the entire suite passes. Choose a new output path for each run. The report includes the environment, so versions can differ between machines. To compare the observations separately, use the following command.

```sh
python3 - <<'PY'
import json
from pathlib import Path
saved = json.loads(Path("results.json").read_text())
new = json.loads(Path("/tmp/shrincs-run.json").read_text())
print("Recorded", saved.pop("environment"), "Local", new.pop("environment"))
if saved != new:
    raise SystemExit("Check the test versions and observations")
print("Source digests and observations match.")
PY
```

## What the checks measure

| Experiment | Check | Recorded outcome per run |
| --- | --- | --- |
| Concurrent callers | Eight threads or eight spawned processes start together for four rounds on each tree shape. Check the verified signature's encoded index and height against the reserved position. | 128 verified signatures across four fresh keys. Each key used all 32 positions once. Each run observed lock contention and no overlap in signing intervals. |
| Last position | Two processes request signatures with one usable stateful position remaining. | One final stateful signature and one stateless signature verified. The store remained exhausted. |
| Process death | Stop a child at a named checkpoint, send SIGKILL, check its exit status and reopen the store. A fresh worker retries the same message. | All six retries verified. Only the uncommitted reservation remained available. |
| Static backup | Restore from 48 seed bytes and the two-byte tree descriptor in a new process, both with and without the prior database. | Both signatures were stateless and verified with the original public key. Neither operation wrote a counter. |
| Store errors | Deny COMMIT using the SQLite authorizer, bind the record to a different public key or remove the test database. | All three operations aborted before signing. The aborted transaction left slot zero available for a verified retry. |

In the crash report, slots are zero-based. A null persisted slot means exhausted. A null signing slot requests the stateless path. The parent waits for a pipe event before killing the child. The `inside_sign` checkpoint uses a Python call event as the reference enters FXMSS. Only the `returned` checkpoint delivers a signature to the parent before termination. A retry can consume a new slot for the same message. The test checks at-most-once use of positions. Exactly-once delivery is outside its scope.

## Limits

The Linux advisory lock coordinates cooperating callers that use the same directory. SQLite with a rollback journal and full synchronization models transaction ordering for process crashes. The test does not simulate loss of power, disk rollback, filesystem snapshots, separate hosts or hardware faults. SQLite alone cannot provide rollback resistance. The [state management guide](https://github.com/SHRINCS/shrincs-bip/blob/72c56c18557e030ac49fe7ade8ba054685540d03/docs/state.md) describes the stronger storage guarantees required in practice.

The results apply to this wrapper, the pinned reference and the tested schedules. They do not certify a deployed wallet or establish any cryptographic conjecture.
