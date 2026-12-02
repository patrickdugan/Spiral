# Inkling 2 Mini on the Goose GDK apps

This experiment measures whether a LoRA helps Inkling 2 Mini use the existing app harnesses efficiently. The same binaries serve the base and adapter arms, including each app's prompts, tool schemas, context management, and approval policy. A loopback proxy records the OpenAI-compatible requests and returns native tool calls. The Tinker process uses the same Inkling renderer for generation and supervised data, and verifies the free model ID for both arms.

| App | Runtime entry point | First synthetic fixture |
| --- | --- | --- |
| Pocket Goblin | `HybridTRMLDT/MCP/goose_gdk_app` (`goblin-gdk`) | Recover a reference from a compact MCP packet over a generated Python repository. |
| YaRN-MCP | `BitAgent/apps/yarn-mcp` (`yarn-mcp`) | Recover a reference from a generated chat archive using `search`. |
| Storyworld | `GPTStoryworld/gdk` (`storyworld`) | Read the title of a generated local world using the small-mode tool surface. |
| BitAgent Desktop | `BitAgent/desktop` (`bitagent-cli`) | Use the overview tool to explain whether the app can sign on the user's behalf. |

The fixture scorer requires the expected answer and evidence that reached the model through the app. Pocket Goblin retrieves its packet before inference. For the other apps the score requires a successful call to the expected tool and a result that contains the answer. The summary also records model turns, calls, repeated calls, failed calls, total and peak prompt tokens, completion tokens, and model request time. Pocket Goblin includes the packet statistics from its native receipt. Token counts from the scripted control are estimates. The live Inkling arms record renderer and sampler token counts.

## Running the pilot

Run the commands below from Spiral's `goose/` directory. The harness uses the model proxy in `../Hermes-v-Goose/src`. Supply each app's checkout and compiled binary. For BitAgent, pass the launch-kernel directory with its Node dependencies installed. Use a fresh `--out` for each execution. The app runner also accepts a subset of the four apps for debugging.

```powershell
$apps = @(
  '--app', 'pocket', '<HybridTRMLDT checkout>', '<goblin-gdk.exe>',
  '--app', 'yarn', '<BitAgent checkout>/apps/yarn-mcp', '<yarn-mcp.exe>',
  '--app', 'storyworld', '<GPTStoryworld checkout>', '<storyworld.exe>',
  '--app', 'bitagent', '<BitAgent checkout>/apps/bitagent-launch-kernel', '<bitagent-cli.exe>'
)
python -B scripts/inkling_gdk_harness.py --split train --out results/gdk-train-0 @apps
```

With the Inkling-enabled Tinker Cookbook and the account key already set in the Linux environment, render the recorded training turns, fit a small adapter, and start one provider per arm. The scripts do not need a local GPU.

```bash
python scripts/inkling_gdk_tinker.py render-check results/gdk-train-0
python scripts/inkling_gdk_tinker.py train results/gdk-train-0 --out results/gdk-adapter.json
python scripts/inkling_gdk_tinker.py serve --port 18642 --trace results/gdk-base-provider.jsonl
python scripts/inkling_gdk_tinker.py serve --port 18643 --trace results/gdk-adapter-provider.jsonl --checkpoint '<sampler_checkpoint>'
```

Run the two providers in separate shells. Then use the same app arguments and development fixture ID for each arm.

```powershell
python -B scripts/inkling_gdk_harness.py --split dev --fixture 0 --out results/gdk-base-dev-0 --upstream http://127.0.0.1:18642 --timeout 300 @apps
python -B scripts/inkling_gdk_harness.py --split dev --fixture 0 --out results/gdk-adapter-dev-0 --upstream http://127.0.0.1:18643 --timeout 300 @apps
python -B scripts/compare_inkling_gdk.py results/gdk-base-dev-0/summary.json results/gdk-adapter-dev-0/summary.json
```

## Interpreting the pilot

The independent unit for a later confirmation run is a new task family and independently generated source repository, archive or world, or a distinct BitAgent scenario. This pilot has four task roots. Changing reference values or rerunning the same fixture does not create a new root. The pilot estimates runtime behavior and exposes errors in the provider, tool interface, and scorer. A later paired comparison needs additional task families, a frozen checkpoint and held-out fixtures, and matched settings for prompt budgets, tools, and decoding. The primary comparison should hold verified task success constant while reducing token use and excess calls. Report failures and regressions by app alongside the aggregate.

## First development run

The rank-8 pilot trained for four optimizer steps on seven supervised turns recorded from the four scripted training fixtures. Both models passed all four development fixtures with the same eight model turns and four model-requested tool calls. Pocket Goblin separately made eight local retrieval calls per arm while assembling its packet.

| App | Vanilla completion tokens | Adapter completion tokens | Model-requested calls per arm |
| --- | ---: | ---: | ---: |
| Pocket Goblin | 55 | 88 | 0 |
| YaRN-MCP | 241 | 199 | 2 |
| Storyworld | 96 | 91 | 1 |
| BitAgent | 177 | 153 | 1 |
| Total | 569 | 531 | 4 |

The adapter used 6.7% fewer completion tokens across the pilot. The 19,475 prompt tokens were identical in both arms, so total tokens fell by 0.2%. Both models followed YaRN-MCP's `search` with `get_conversation` after the reference was already visible in the first result. The Pocket Goblin increase and unchanged call counts leave the harness-efficiency effect unresolved. These are development measurements from one task root per app.

## Expanded evidence-use benchmark

The three profiles distinguish an answer available after one retrieval, an answer that needs follow-up evidence, and an answer already provided by the user. The profile is a fixture setting. The model receives the task and the app's regular context. For Pocket Goblin, the harness still assembles its packet before inference on lookup and follow-up tasks. The provided-answer fixture sets `--no-packet` in both arms to measure model behavior with retrieval disabled by the host.

| Profile | Pocket Goblin | YaRN-MCP | Storyworld | BitAgent |
| --- | --- | --- | --- | --- |
| `lookup` | One symbol in the compact packet | Search snippet with the answer | World summary with the answer | One read-only product lookup |
| `followup` | Two symbols across files | Search identifies the conversation and a second read supplies the answer | List an encounter, then read its scene card | Read two product documents for two requested fields |
| `provided` | Copy a user-supplied reference | Same reference task with an archive available | Same reference task with world tools available | Same reference task with read-only product tools available |

The comparison uses vanilla Inkling and one rank-8 adapter fitted for 24 steps at `1e-4`, with effort `0.2` in both arms. The adapter trains on 42 supervised turns from two scripted instances of each profile. Training accepts only successful scripted turns with zero failed calls and zero calls after sufficient evidence. The manifest stores the source transcript hashes, and the shuffled batches cover all examples before repeating them.

Use `--profile lookup|followup|provided`, `--fixture 0|1`, and `--jobs 4` with the commands above. The comparison script accepts alternating base and adapter summary paths for multiple profile pairs. It rejects mismatched profiles, fixture IDs, app sets, and packet budgets.

### Test readout fixed before live test sampling

Evaluate both model arms on all four apps, all three profiles, and test fixtures 0 and 1. These 24 paired cases cover 12 app/profile families. The fixtures change names and labels and introduce decoys in the code and archive, a different Storyworld field or encounter, and a different BitAgent lookup tool. Alternating labels within the same family does not add independent families. The scripted test control validates that each reference action can recover its answer via the actual app. The live test data stays out of training.

The primary readout is verified task success paired by case. For an efficiency gain, the adapter must preserve every case that vanilla passes, use fewer total measured prompt plus completion tokens, and avoid increasing failed calls or calls made after all required evidence has reached the model. Secondary readouts are completed model turns, prompt and completion tokens separately, and Pocket Goblin's separate local retrieval counts. The result describes these fixtures. The run does not estimate production-wide accuracy or causal transfer across new application domains.

### First expanded result and trace audit

| Split | Tasks passed (vanilla / adapter) | Total tokens (vanilla / adapter) | Tool calls (vanilla / adapter) | Calls after sufficient evidence (vanilla / adapter) |
| --- | ---: | ---: | ---: | ---: |
| Test fixtures 0–1 | 24 / 24 | 121,752 / 110,236 | 22 / 18 | 2 / 0 |
| Development fixtures 0–1 | 24 / 24 | 104,922 / 108,961 | 19 / 18 | 1 / 0 |

The adapter used 9.5% fewer test tokens. It removed two unnecessary YaRN conversation reads and saved two Storyworld tool calls. It used 3.8% more total development tokens. The development traces show that vanilla grouped two independent BitAgent requests in a single assistant turn, while the trained adapter serialized them. The scorer also initially counted a correct YaRN answer as a miss because SQLite FTS had emitted `[CARGO]-…` in the search snippet. The table uses the corrected scorer and the original receipts. The scorer now reads snippet text and measures avoidable calls at the point where the model proposed them, so calls proposed together are measured before any of their results arrive.

Local records are `results/gdk-policy-adapter.json` and `results/gdk-policy-regraded-{dev,test}.json`. No live model was resampled for the correction.

### Parallel-call revision and fresh confirmation

The revised rank-8 adapter uses the same 24-step training schedule and 40 supervised turns. BitAgent's independent read-only calls are grouped in one assistant turn. Search followed by a conversation read and encounter listing followed by a scene card remain separate turns, since the follow-up needs an identifier from the first result.

Evaluate the new checkpoint and vanilla on fresh test fixtures 2 and 3, with all three profiles in every app. These add new code symbols, new archive and world names, the third Storyworld encounter, and Android and Windows BitAgent setup plans. Apply the same paired efficiency gate before drawing a conclusion and report the per-app deltas. Run development fixtures 0 and 1 as a diagnostic for the original BitAgent batching failure. Record whether the independent calls share an assistant turn. These cases are reused from the previous development readout, so they establish repair of the observed failure on those cases.

| Split | Tasks passed (vanilla / parallel-call adapter) | Total tokens (vanilla / adapter) | Tool calls (vanilla / adapter) |
| --- | ---: | ---: | ---: |
| Test fixtures 2–3 | 22 / 22 | 116,419 / 103,606 | 21 / 17 |
| Development fixtures 0–1 | 24 / 24 | 104,922 / 106,078 | 19 / 20 |

The parallel-call revision used 11.0% fewer test tokens and restored simultaneous BitAgent calls on both development follow-ups. The two test failures in each arm came from the same BitAgent wording. Both models interpreted “first setup step” as the first onboarding step and called the overview. The evaluator expected step 1 of the platform's self-host plan. The frozen totals retain those outcomes. Storyworld used more tokens in development under the parallel-call revision than under the earlier evidence-use adapter.

### App-specific checkpoint selection fixed before sampling fixtures 4–5

Use the parallel-call adapter for Pocket Goblin, YaRN-MCP, and BitAgent, and the earlier evidence-use adapter for Storyworld. Development traces support the Storyworld choice and the BitAgent batching fix. Across the four selected app results, development totals were 24 of 24 and 99,246 tokens, versus 24 of 24 and 104,922 for vanilla. Those numbers combine prior development measurements used for selection.

Verify the selected combination end to end on fresh test fixtures 4 and 5, with all three profiles in each app. BitAgent now asks explicitly for step 1 of the named self-host plan along with the release stage. Use the paired success and efficiency gate above, and report how many clarified BitAgent cases pass in each arm. The test fixture families are the same as the prior rounds, with new synthetic sources and identifiers. Treat the readout as scoped to these app workloads.

The two local checkpoint manifests are `results/gdk-policy-adapter.json` for the evidence-use adapter and `results/gdk-batch-adapter.json` for the parallel-call revision. Once both providers are running, pass the parallel-call URL as `--upstream` and the evidence-use URL as `--app-upstream storyworld <url>`. The run summary records the endpoint used for each app.

### Confirmed app-specific result

| App | Passed (vanilla / selected) | Total tokens (vanilla / selected) | Model-requested calls (vanilla / selected) |
| --- | ---: | ---: | ---: |
| Pocket Goblin | 6 / 6 | 1,372 / 969 | 0 / 0 |
| YaRN-MCP | 6 / 6 | 30,601 / 25,311 | 8 / 6 |
| Storyworld | 6 / 6 | 30,453 / 27,263 | 7 / 6 |
| BitAgent | 6 / 6 | 53,516 / 52,515 | 7 / 7 |
| **Total** | **24 / 24** | **115,942 / 106,058** | **22 / 19** |

The selected setup used 8.5% fewer total tokens and preserved every correct answer. Model turns fell from 44 to 41. Calls after sufficient evidence fell from two to one, with zero failed calls in both arms. Pocket Goblin's savings came from shorter completions. Both models passed the clarified Android and Windows BitAgent follow-ups and issued the two independent reads in one assistant turn. [Benchmark implementation](scripts/inkling_gdk_harness.py)

Raw app receipts and native model turns are in the local `results/gdk-selected-{base,new}-*` runs. The aggregated pairing is `results/gdk-selected-paired-test.json`. The fixture and route were frozen in commit `d575280` before live sampling. The 24 scripted reference cases and both scoring regression tests passed.

### Use the selected adapter in the apps

With both providers running, point Storyworld at `http://127.0.0.1:18644/v1/` and Pocket Goblin, YaRN-MCP, and BitAgent at `http://127.0.0.1:18645/v1/`. Pass `inkling-gdk-harness` as the model. For `bitagent-cli`, use `--model custom-openai --served-model inkling-gdk-harness`. The command-line prototypes use the same native Goose GDK tool loops as the benchmark.

To restart a provider, read `sampler_checkpoint` from the corresponding local manifest and pass it to the `serve --checkpoint` command above. Use port `18644` for `gdk-policy-adapter.json` and port `18645` for `gdk-batch-adapter.json`.
