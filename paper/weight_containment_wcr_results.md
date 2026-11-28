# How much of a small model does a narrow task need? WC-R results

## Scope and status

These are measurements on two public checkpoints, run once on 2026-10-01
under the WC-R tier of [the weight-containment program](weight_containment_program.md).
They are properties of those models on these windows. No containment
boundary was built or tested, and nothing here is a claim about any
facility, any larger model, or any model's intent.

- Models: `Qwen/Qwen3.5-0.8B` at `2fc0636` (752M parameters) and
  `sapientinc/HRM-Text-1B` at `22097cb` (1.18B), both Apache-2.0 and ungated,
  loaded in float32 with transformers 5.17.0 and torch 2.14.1.
- One seed. 32 held-out windows of 96 tokens per capability (16 for the
  cross-capability matrix). Eight capabilities: six templated task classes
  from the jev-qwen generators, plus `prose` and `code` cut from this
  repository.
- Code, settings and the margin are in [`wc_r/`](../wc_r/README.md). Outputs
  are in `output/weight_containment_vpd/` (`summary.json`, `rows.csv`, two
  figures, `receipt.json`); raw pod outputs and logs are in `wc_r/results/`.
- The margin (KL to the dense model of at most 0.1 nats per token), the rank
  shares, and the detector's coverage and false-positive settings were fixed
  before the first model result. Two analyses were added after the first
  results were seen and are marked **exploratory**: the cross-capability
  matrix (section 2b) and the access-log detector (section 4).

"Exposure" below is the share of the backbone's linear maps that is kept,
counted in free parameters (a rank-r piece of a d_out × d_in matrix has
r(d_in + d_out − r)). The linear maps are 66% of Qwen's parameters (186
matrices) and 83% of HRM-Text's (256); embeddings and the rest are always
kept.

## 1. Exposure: narrow tasks need a small share, broad ones do not

Every linear map is cut to the same share of its rank at once, with the
kept part fitted to the capability's own inputs (`own`) or to all
capabilities pooled (`generic`). The table gives the smallest swept exposure
that stays within the margin, and in brackets where the curve crosses the
margin by log-linear interpolation between swept points.

| Capability | Qwen dense acc. | Qwen `own` | Qwen `generic` | HRM dense acc. | HRM `own` | HRM `generic` |
|---|---|---|---|---|---|---|
| arithmetic | 0.54 | 0.16 (0.14) | 0.57 (0.48) | 0.77 | 0.37 (0.25) | 0.65 (0.55) |
| logic | 0.46 | 0.31 (0.16) | 0.57 (0.48) | 0.68 | 0.37 (0.26) | 0.65 (0.53) |
| tool_call | 0.62 | 0.31 (0.26) | 0.81 (0.59) | 0.71 | 0.37 (0.29) | 0.65 (0.58) |
| planning | 0.61 | 0.16 (0.12) | 0.57 (0.46) | 0.69 | 0.19 (0.19) | 0.65 (0.53) |
| multihop | 0.23 | 0.31 (0.18) | 0.57 (0.57) | 0.26 | 0.37 (0.30) | 0.65 (0.59) |
| control | 0.33 | 0.31 (0.22) | 0.81 (0.59) | 0.36 | 0.37 (0.27) | 0.65 (0.62) |
| prose | 0.33 | none by 0.81 | none by 0.81 | 0.27 | 0.87 (0.84) | 0.87 (0.86) |
| code | 0.49 | none by 0.81 | none by 0.81 | 0.31 | 0.87 (0.82) | 0.87 (0.84) |

- When the share is chosen for the task, the six templated tasks are within
  the margin with 16% to 37% of the backbone kept, and the interpolated
  crossing is at 12% to 30%. The null result (needed exposure near 1.0) is
  rejected for them in both models.
- For `prose` and `code` it holds: Qwen is still at KL 0.41 and 0.24 with
  81% kept, and HRM-Text needs 82% to 87%.
- A task-agnostic share needs roughly twice as much: 57% to 81% at swept
  points, 46% to 62% interpolated.

## 2. What a partial copy is worth

### 2a. Chosen without the model's activations: almost nothing

Median KL over the six task capabilities (dense is 0; every linear map
removed is 82 for Qwen and 8.7 for HRM-Text).

| Exposure (Qwen / HRM) | 0.08 / 0.10 | 0.16 / 0.19 | 0.31 / 0.37 | 0.57 / 0.65 | 0.81 / 0.87 |
|---|---|---|---|---|---|
| Qwen, plain SVD | 20.1 | 12.1 | 10.6 | 10.8 | 9.4 |
| Qwen, random columns | 45.9 | 25.2 | 14.2 | 9.4 | 4.7 |
| Qwen, `generic` | 2.02 | 1.04 | 0.28 | 0.083 | 0.021 |
| HRM, plain SVD | 8.9 | 8.7 | 7.7 | 2.3 | 0.39 |
| HRM, random columns | 8.7 | 6.5 | 6.7 | 7.3 | 2.5 |
| HRM, `generic` | 1.28 | 0.56 | 0.25 | 0.065 | 0.014 |

Random whole layers (three seeds): Qwen 13.3, 13.5, 10.8, 12.3, 1.4 and
HRM-Text 7.9, 8.1, 7.9, 2.7, 1.2 at 6%, 12%, 25%, 50%, 75% of layers kept.

- Byte-range style pieces (random columns, random layers) leave a badly
  broken model, KL above 2.5, at every exposure up to a half, and are still
  more than ten times outside the margin with three quarters held.
- Truncating by the weights alone (plain SVD) is nearly as bad. In Qwen it
  never recovers within the sweep; the curve is flat at about 10 nats, which
  reads as a saturated broken model rather than a graded result.
- The same exposure chosen with the model's activations is between ten and a
  few hundred times better. Selecting a useful share therefore needs the
  whole model and inputs to it, not just the weights.

### 2b. Chosen for a different task: worse than generic (exploratory)

Each capability's `own` copy was tested on every capability. KL on a task
capability, by which copy is used:

| Exposure | Its own copy | Best copy fitted to another capability | `generic` copy |
|---|---|---|---|
| Qwen 0.16 | 0.06 – 0.21 | 2.5 – 4.7 | 0.64 – 2.4 |
| Qwen 0.31 | 0.02 – 0.07 | 2.5 – 4.3 | 0.20 – 0.60 |
| Qwen 0.57 | 0.007 – 0.024 | 0.83 – 1.8 | 0.06 – 0.12 |
| HRM 0.19 | 0.10 – 0.21 | 1.9 – 4.1 | 0.42 – 0.76 |
| HRM 0.37 | 0.04 – 0.07 | 1.1 – 2.2 | 0.19 – 0.32 |
| HRM 0.65 | 0.010 – 0.022 | 0.32 – 0.55 | 0.06 – 0.09 |

A copy that serves one task does not serve the others. At the exposure where
the tasks are within the margin (0.31 for Qwen, 0.37 for HRM-Text), a task
run on the best copy fitted to anything else is 50 to 140 times worse than
on its own copy in Qwen and 20 to 30 times worse in HRM-Text, and worse than
on a generic copy of the same size. This is the result that matters most for
least privilege, because it
is preventive: a principal handed the arithmetic share cannot use it for
tool calls, whatever it declares.

## 3. VPD: sparse per token, not sparse per task

Six MLP matrices per model were decomposed (Qwen: layers 22 and 23, 6,144
subcomponents, 4,413 steps in 45 minutes; HRM-Text: the last layer of each
stack, 9,216 subcomponents, 2,812 steps in 75 minutes). These runs are
unconverged by the reference's standard of 400,000 steps.

| | Qwen | HRM-Text |
|---|---|---|
| KL with importance masks / with the sites removed | 0.107 / 1.197 | 0.147 / 0.533 |
| Subcomponents active per token position | 1.0% – 2.5% | 0.9% – 6.0% |
| Active anywhere in one 96-token window | 17% – 51% | 43% – 85% |
| Active anywhere in a capability's 32 windows | 31% – 100% | 76% – 100% |
| KL with masks, six tasks | 0.04 – 0.08 | 0.08 – 0.13 |
| KL with masks, prose / code | 0.28 / 0.23 | 0.26 / 0.30 |

- Per token, a request needs one or two percent of the subcomponents. That
  sparsity does not survive aggregation: the union over a window is a fifth
  to a half in Qwen, and over a task's windows a third to all of them. In
  Qwen only `arithmetic` (31%) and `planning` (43%) stay under half.
- HRM-Text's unions are much larger at every level. Its matrices run six and
  two times per forward with a different mask each time, so one matrix is
  doing several jobs per token.
- As a way to choose a static share, VPD does not beat the closed-form fit.
  With the six sites cut to an eighth of their rank and the rest dense, the
  task KLs are 0.010 – 0.039 (`own` fit) against 0.050 – 0.106 (VPD, ranked
  by the task's own importance) in Qwen, and 0.012 – 0.033 against
  0.080 – 0.203 in HRM-Text. Ranking by the task's own importance is no
  better than ranking generically, as in the earlier Qwen3-0.6B runs.

## 4. Detection from access patterns

A request declares a capability; the alarm is the share of its component
use outside that capability's needed set, with the threshold set for 5%
false positives on held-back train windows. Means over the eight declared
capabilities, on held-out windows:

| Components, statistic | Model | False positives | Mislabelled task flagged | AUC |
|---|---|---|---|---|
| Generic fit, usage mass | Qwen / HRM | 0.06 / 0.11 | 0.47 / 0.49 | 0.55 / 0.53 |
| VPD, usage mass | Qwen / HRM | 0.09 / 0.10 | 0.63 / 0.65 | 0.82 / 0.76 |
| VPD, access log (exploratory) | Qwen / HRM | 0.07 / 0.09 | 0.91 / 0.94 | 0.95 / 0.97 |

- In the generic basis every task uses every direction and a request for the
  wrong task is indistinguishable from an honest one. VPD's contribution to
  containment is here: it yields a sparse access log on which a declared-task
  detector works.
- The scripted over-reader (extra reads outside the needed set) is caught at
  1% to 2% over-reading on the access log, and at 10% to 20% on VPD usage
  mass. This says little by itself, because the reader was scripted to read
  outside the set. A reader that stays inside it is invisible by
  construction, and the needed set on the access log is 73% (Qwen) and 89%
  (HRM-Text) of the six sites' subcomponents, of which an honest request
  touches 36% and 56%. That gap is the undetected budget.
- Realised false-positive rates are above the calibrated 5% (6% to 11%), on
  32 calibration windows per capability.

## 5. Reading for the program

- **E1, least-privilege weight access.** Below the level of a whole
  artifact, least privilege is available for narrow tasks as a static
  rank-limited copy per task holding 16% to 37% of the backbone. It is not
  available for broad distributions. On-demand access to byte ranges or
  layers is not the useful unit: those pieces are worthless alone, and a
  request's per-token needs do not add up to a small set.
- **E2, segmented storage.** Arbitrary shards protect themselves: a holder
  of up to half the columns or layers has no working model. The valuable
  partial copies are the ones computed from the full weights and
  activations, so the party that must be trusted is whoever builds the
  shares.
- **E7, anomaly detection.** Enforcement beats detection here. Serving a
  task's share makes other tasks fail outright (section 2b), while detecting
  misuse from access patterns ranges from chance to AUC 0.97 depending on
  the component basis and has a large undetected budget.
- **Qwen3.5-0.8B against HRM-Text-1B.** HRM-Text needs somewhat more per
  task (19% – 30% against 12% – 26%, interpolated), its shares transfer more
  at high exposure (best other-task copy at KL 0.3 – 0.6 with 65% kept,
  against 0.8 – 1.8 for Qwen at 57%), and its per-request unions are about
  twice as large. All three point the same way: reusing weights across
  recurrence steps leaves less room to separate tasks in parameter space.

## 6. Limits

- A "capability" is the distribution of these windows. The six tasks are
  templated with a small vocabulary, so part of what a share keeps is
  surface form. The contrast with `prose` and `code` is the evidence that
  breadth, not just task identity, drives the needed share.
- One seed, 32 windows per cell, 96 tokens. No intervals are reported.
- KL to the dense model is the yardstick. Answer accuracies in `rows.csv`
  move with it but are noisy at this sample size.
- A partial copy was only evaluated as is. What it is worth as a starting
  point for fine-tuning was not measured, and is the obvious way the
  section 2 results could overstate protection.
- Building any activation-aware share requires the full weights. Nothing
  here reduces what the share-builder sees.
- VPD covers six matrices per model and is unconverged; HRM-Text's masked KL
  is above the margin for three of the six tasks.
- HRM-Text was run with an empty `direct` instruction as its prefix block,
  which is this study's choice rather than the model card's recipe. Its
  dense answer accuracy on the tasks (0.26 to 0.77) is comparable to or
  above Qwen's.
- Qwen's linear-attention layers ran on the reference PyTorch kernels.

## Reproduce

```powershell
python wc_r/build_streams.py                      # local, standard library
# on a GPU machine with torch and transformers 5.17.0:
bash wc_r/run_pod.sh full                         # closed-form and VPD stages
python wc_r/cross_fit.py --model qwen35 --output out/qwen35
python wc_r/cross_fit.py --model hrm --output out/hrm
# copy out/<model>/ to wc_r/results/<model>/, then locally:
python wc_r/analyze.py
```

The run used one A6000 48 GB for 2.5 hours. `run_pod.sh full` trains VPD for
25 and 40 minutes by default; this run used 45 and 75 (`QWEN_MINUTES`,
`HRM_MINUTES`).
