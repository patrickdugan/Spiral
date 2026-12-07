# Agent execution brief: SPIRAL-NET-01

Work only from the immutable prep branch and its pinned dependencies. Push results on a new research/spiral-net-01-run branch and link the exact commit, sanitized receipts and CI. Keep the original prep branch, main, Jurassic Bitcoin, IOB and other concurrent feature branches unchanged.

## Gate 0: preflight and ownership

Replay the prep tests, KLVM-10 CI receipt and static source pins. Verify installed stock node/miner binaries and the exact source revision of any research build, with hashes and build flags. Use fresh disposable directories, distinct ports, isolated custom Signet challenge, test-only keys and valueless synthetic coins. The agent must own every node/process it changes. Never reuse another worker's wallet or datadir; never print or commit cookies, keys, descriptors, private config, raw private logs or wallet state. If the agent cannot establish isolation, stop that lane and record BLOCKED.

Download/build dependencies before entering an isolated runtime. Private-lab runtime has loopback-only RPC and no external peers; only the explicitly owned private lab participants may connect. Confirm the running network, expected challenge and observed peer set before every private-lab phase. Preserve existing research activation restrictions. Do not start patched public nodes. No changes to consensus, relay flags, compiler, proof statements or arithmetic optimizations during the baseline run.

## Gate 1: stock public Testnet4 / public Signet observation

On existing operator-approved stock Testnet4 observers, use observe_testnet4.py with explicit absolute CLI and datadir, RPC port, independently verified CLI SHA256 and fresh output file. Use two distinct observers if available. Reconcile the two archived stock receipts by active block hash and reported transaction membership. If pruned, retain header-only evidence. Report missing nodes, unsynced or stale tips, no peers, differing hashes, and unavailable block bodies as such. Do not launch wallet operations, generate transactions, fund outputs, request faucet coins or broadcast anything. Default public Signet, if inspected, is also stock/read-only; record the independently authenticated network identity, challenge/checkpoint and chain state. Genesis alone cannot distinguish custom Signets. No public experimental P2MR/TXCOMMIT/CAT semantics.

## Gate 2: isolated stock custom Signet

Follow the existing pinned Private Signet README and the stock signet job in private-signet.yml for the already registered benign stock wallet and DLC fixtures. Use only locally created synthetic lab funds, fresh keys and authorized signer. Record setup/build hashes, challenge fingerprint, miner/observer versions and owned peers; confirm agreement on height, all tested block hashes, chainwork, and the expected stock outputs. Report standard relay and actual confirmation separately. Use official matching miner tool from the pinned Core build. Do not expose signer data. Stop owned nodes only.

## Gate 3: isolated patched custom Signet

Use the existing checked-in private lab and pinned research build as documented; the historically tested A/B fixture suite is the scope. Run only the already registered local fixtures under the existing isolated workflow, not new public transactions or new unauthorized-spend constructions. Capture expected versus observed verdict matrices for research-on, research-off, and stock observer where the existing harness supports them. Separate interpreter verdict, mempool verdict, block acceptance, active-chain agreement, and clean teardown. Expected legacy-rule disagreements remain isolated research observations. If an unexpected divergence occurs, freeze evidence and stop; never alter consensus or weaken tests to obtain green. Public deployment remains disabled.

## Gate 4: Circle block lifecycle on disposable regtest first

Use the pinned existing keyless-circle-regtest workflow and original 72-stage Fibonacci PLONK fixture. Reconcile source version and fixture manifest, run original interpreter regression, then the existing isolated block harness. Require complete linked-state and amount accounting, original program identity, actual block acceptance, and stable post-restart active-state observation. No application statement promotion: this is the Fibonacci verifier, not M16/Nova or a production payout proof.

The separate archived 43195556843 run failed in test-harness block assembly; report its reproduction or resolution separately. Reorg/reindex are optional independent gates using existing local lifecycle tests, with explicit before/after observations. If those lifecycle tests are unavailable on the chosen pinned source, report NOT_RUN or BLOCKED. Do not change protocol semantics or generate a new attack case. Any harness correction is a separate reviewed commit and must preserve the expected oracle/test cases. A failed run cannot be called a consensus result.

Capture stage count, link count, serialized weight and maximum observed total main+alt stack, validation wall/CPU time if measured, accepted expected fixtures, rejection outcome counts, active tip, restart/reorg/reindex status, and proof-fragment availability/recovery observations. The historical 3,437,720 WU is an aggregate transaction measurement, not a validated full-block weight budget. Missing recovery or data-availability guarantees remain open. Only if all relevant regtest gates are verified and the existing custom-Signet harness can replay the same fixed fixture without changes to consensus may the agent attempt that same isolated positive fixture there. Otherwise retain a blocked Circle Signet integration gate.

## Gate 5: receipts and final verdict

Copy receipt-template.json to a fresh run directory, fill every field using measured evidence, and record PASS, FAIL, BLOCKED or NOT_RUN per lane. Preserve logs privately; publish only sanitized receipts and hashes. Required evidence: exact Spiral commit and source dependencies, binary hashes, node version/network/activation and isolation, source fixture identity, expected/observed status, measurements, independent observer agreement, and teardown result. Record every skipped step and exact blocker. Hash public artifacts and commit them to a fresh branch. No testnet/signet completion claim for an unrun lane. No production security, stock enforcement of research rules, complete compiler theorem, cryptographic soundness, or on-chain M16/Nova claim.

Preferred machine: Linux/WSL2 CPU; reuse the already pinned builds when their identity can be checked. No GPU/QPU requirement. Never consume real funds. If compute, storage, nodes or dependencies are missing, report the blocker rather than improvising an unpinned build or modifying another workspace.
