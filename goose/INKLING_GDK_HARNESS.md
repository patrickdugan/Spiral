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

From this checkout, supply each app's checkout and compiled binary. For BitAgent, pass the launch-kernel directory with its Node dependencies installed. Use a fresh `--out` for each execution. The app runner also accepts a subset of the four apps for debugging.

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
