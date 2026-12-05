# Soft forks as decentralized coordination games

## Historical evidence and conditional models of Bitcoin consensus evolution, 2009–2026

Research draft v0.1 · 2026-12-04

### Abstract

Bitcoin upgrades can tighten block validity while retaining compatibility with the older validity predicate. Adoption nevertheless depends on the distribution of validators, miner policies, and economic acceptance. This exploratory study compiles a curated 16-event ledger, reproduces lock-in and activation heights for SegWit and Taproot from 23 published period aggregates, and analyzes seven reported inter-block intervals from the 2026 BIP110 enforcement branch. We derive sharp partial-identification bounds for the fraction of enforcing hashrate conditional on bounds on signaling fidelity, stress-test the statistical assumptions of versionbits thresholds, and compare exact and Monte Carlo finite-horizon equal-work hitting probabilities. These models distinguish a readiness signal, a mandatory-signaling rule, actual feature enforcement and economic adoption. Source data are published aggregates and reported branch timestamps; independent mainnet header replay is prepared but not executed. The study is descriptive and conditional rather than a causal estimate of any actor's influence or a forecast of a future fork.

## 1. Scope and method

An episode is the introduction, attempted introduction, or emergency repair of consensus rules. BIP91, BIP148 and SegWit are linked events within a single episode, and BIP50 is an accidental consensus split and recovery, rather than a planned feature deployment. The ledger is curated, not exhaustive; its rows cannot be used as independent trials or a denominator for an activation success rate. A height may describe the final version-enforcement boundary, an incident, a lock-in boundary, or a feature activation. These are distinguished in the qualification column. For IsSuperMajority deployments, the later 950/1000 minimum-version boundary is recorded; the 750/1000 stage had different effects. The BIP90 buried heights are the modern reference, not a reconstruction of all historical transitions. BIP42 is a deployed correction with distant effects, not a historical activation-threshold observation.

For every episode, keep distinct: proposed predicate; implementation release; activation state machine; lock-in; feature enforcement; valid-chain continuity; post-activation economic recognition; actual feature usage. Compatibility is defined relative to the same ancestry: V_new(h) is a subset of V_old(h). A temporary restriction can expire relative to its own activation history, and a follow-up change of proof of work is a separate consensus change. BIP110 is an especially clear example of divergence during mandatory signaling prior to the intended feature activation.

The primary historical context is Bitcoin Optech's activation history [1], the contemporaneous BIP66 alert [2], original BIPs [3–9], and Bitcoin Core's Taproot release notes [10]. The 2013 BIP50 post-mortem [11] gives a useful control for emergency economic coordination: the incompatible 0.8 branch initially had roughly 60% of hashrate, then large pools switched to the older compatible branch. This illustrates how fixed-hashrate models can fail to describe actual recovery. The 2023 governance study [12] covers 34 consensus forks across Bitcoin and Bitcoin Cash. Its scope is broader than this initial calibration cohort.

## 2. Published aggregate replay

`data/signaling_windows.csv` contains 20 consecutive SegWit windows (bit 1, 1916/2016) and the first three Taproot windows (bit 2, 1815/2016), ending with each first successful threshold. Counts were transcribed from the published historical tables [13,14]. The aggregate replay locates the first qualifying period and advances to the next boundary for LOCKED_IN. Under the original SegWit timing rules, activation is one more 2016-block period later. Taproot additionally requires its minimum height 709632. BIP9 and BIP341 differ in timeout precedence; no full state-machine or MTP replay is claimed. The result matches the documented heights.

| Deployment | Windows | First signaling | Last pre-qualifying | Qualifying | Lock-in | Active |
|---|---:|---:|---:|---:|---:|---:|
| SegWit | 20 | 451/2016 | 1440/2016 | 2016/2016 | 479808 | 481824 |
| Taproot | 3 | 823/2016 | 1690/2016 | 1983/2016 | 687456 | 709632 |

These are descriptive trajectories, with selected windows ending on a first success. In particular, the counts cannot establish whether BIP148, BIP91, exchange policy, negotiated agreements or other influences caused the transition. In BIP91, 269/336 blocks signal a separate readiness bit, and activated clients require the SegWit signal subject to the SegWit state. BIP148 uses a scheduled MTP boundary. Their rules should not be counted as independent feature activations.

### BIP110 case study

The canonical specification [9] was marked Closed on 2026-08-09 following a split and stalled mining. A contemporary report [15] puts the preceding signaling rate at 2.53%. The branch history [16], a participant source, describes divergent blocks at 961632 on 2026-08-08, eight SHA-256d blocks on the minority branch, and a subsequent switch of proof-of-work algorithm at 961640. It states that the original substantive restrictions never reached ACTIVE under the original schedule. The first divergent block is not a feature activation. The two block hashes at the divergence are given by [16] and remain to be checked against raw headers:

- BTC: `00000000000000000000d1e01392faa65ceeaed307f0a3159144b84146ff24ba`
- enforcement branch: `0000000000000000000169eb6f811ddbd0daf343af7b62180cdb13e7c78dbc16`

Seven reported header timestamp differences span 477.0381 hours, with mean 68.1483 hours. Under a constant-rate Poisson model with fixed inherited difficulty and a fixed sample of seven exponential interarrival times, the maximum-likelihood arrival-rate ratio to one block per 600 seconds is 0.244565%. An equal-tail 95% interval under those assumptions is [0.09833%, 0.45627%]. This is a rate ratio against a target benchmark rather than a directly measured contemporaneous share of global hashrate. Header timestamps are miner-chosen, branch allocation can change, and the endpoint was selected in light of the later proof-of-work switch. The interval is a model-based illustration, not a robust confidence statement about actual hashrate.

## 3. Sharp partial identification of enforcement

Define e=P(enforcement), t=P(signal|enforcement), f=P(signal|no enforcement), where probabilities refer to hashrate-weighted candidate block production at a fixed decision epoch. Let s=P(signal). Then s=e*t+(1-e)*f. For externally justified f<=F<1 and t>=T>0, the sharp feasible interval is

    max(0,(s-F)/(1-F)) <= e <= min(1,s/T).

Proof: at fixed e, the allowed t in [T,1] and f in [0,F] yield every s in the closed interval [e*T, e+(1-e)*F] by continuity of a linear map over a rectangle. Solving both inequalities gives the result, including existence for every e within the bounds. With F=1 drop the lower constraint; with T=0 drop the upper constraint. Without restrictions the identified set is all of [0,1]. This is a partial-identification result, not a claim that historical miners obey a particular fixed T or F. A signaling block may be produced by a miner who enforces transaction rules yet mines on an unvalidated parent; the definition of enforcement must encompass parent validation if the aim is chain safety. The historical BIP66 alert motivates this distinction. No novelty or mechanized proof is claimed; the algebra is elementary and tested over feasible parameter grids.

## 4. Signaling under temporal dependence

Let X count signals in one n-block window, with threshold k. Under iid Bernoulli sampling X~Binomial(n,s). A simple stress model instead samples a latent per-window P~Beta(alpha,beta), then X|P~Binomial(n,P). Set alpha=s*(1/rho-1), beta=(1-s)*(1/rho-1) for a given intraclass correlation rho in (0,1). Then E[X]=n*s and Var(X)=n*s*(1-s)*(1+(n-1)*rho). This stylized exchangeable model approximates possible policy changes or common shocks; mining pool concentration alone does not imply such correlation when pool discovery is independent and policies stationary.

At marginal s=92%, n=2016, the computed probabilities are:

| rho | 1815/2016 threshold | 1916/2016 threshold |
|---:|---:|---:|
| 0 | 99.9311% | 0.00000512% |
| .001 | 96.6073% | 0.073372% |
| .01 | 77.8978% | 12.9948% |
| .05 | 70.2098% | 38.1842% |

Correlation of 0.01 increases the model variance by 21.15x. These are hypothetical parameters, not fitted historical correlation. In the beta-binomial stress model, even a high threshold can be reached in a favorable latent window without evidence that the same rate persists afterward. A larger window can reduce independent sampling noise yet retain uncertainty in the latent regime.

## 5. Conflict exposure and finite-horizon recovery

Let v be the probability that an independent block-production opportunity on a common chain yields a block violating the added predicate. The probability of at least one such incompatible candidate by opportunity n is 1-(1-v)^n. At v=0.01 and n=144 it is about 76.5%; at v=0.05, about 99.94%. This is exposure to a conflicting candidate, conditional on the model, not a probability of a durable fork or double spend. The presence of incompatible validators and economic actors is a separate issue. A mandatory signaling rule expands exposure to every block omitting a required bit; the actual v may change sharply at the deadline.

After a split, use two equal-difficulty branches with fixed strict-branch discovery share q and initial strict-branch deficit z>0. Let H(z,m) be the probability of reaching equal accumulated work within m total discoveries. Then H(0,m)=1, H(z,0)=0 for z>0, and H(z,m)=q H(z-1,m-1)+(1-q)H(z+1,m-1). The absorbing random walk implements this recursion by propagating only mass that has not reached zero. Its infinite-horizon limit is (q/(1-q))^z for q<1/2, and 1 otherwise. Equal work is a mathematical hitting event; tie-breaking, network latency and willingness to reorganize determine what follows.

| q | z | exact within 144 | 50,000 trial Monte Carlo | eventual |
|---:|---:|---:|---:|---:|
| .25 | 6 | .001371742 | .0012 | .001371742 |
| .40 | 6 | .087135924 | .08596 | .087791495 |
| .50 | 6 | .618445466 | .61914 | 1 |
| .60 | 6 | .992532632 | .99300 | 1 |

144 total block discoveries would have expected duration one day only at an aggregate discovery rate of one block per ten minutes. The model neither includes retargeting nor endogenous allocation. Deterministic exact finite-horizon DP is the reference; seeded Monte Carlo is a cross-check rather than an estimator for tiny tail probabilities. Unit tests exhaustively enumerate small paths and test interval sharpness, edge cases, and header parsing. The original Genesis header provides a fixed PoW verification fixture.

## 6. Proposed extension: evidence-gated deployment research

Develop a historical event-sourced simulator with a chain-specific validity predicate and deployment state, pool-specific header and parent validation behavior, propagation delay, independently configured validating economic nodes, and adaptive mining allocation. For each historic episode replay information available at the decision date. Test candidate mechanisms with held-out episodes rather than fitting each case to its known outcome. At minimum retain a counterfactual in which a deployment can time out, mandatory signaling can reject blocks without feature violations, and a temporary rule expires. Explicitly separate rewards, fees, exchange recognition, and chain work; economic weights are a latent network quantity rather than node-count percentages. For emergency cryptographic migration, introduce a calibrated time-to-break distribution and distinguish old-signature sunset, new signature support and transfer feasibility. Report uncertainty in adoption and loss, with no prediction of cryptographic breaks.

Measure (a) readiness-to-enforcement error, (b) first conflicting candidate, (c) number of incompatible confirmations, (d) duration of chain divergence, (e) excess expected orphaned work, (f) availability and settlement interruptions, and (g) feature adoption. Include BIP66 and 2013 as negative controls for interpreting a high signaling or hashrate observation. Use Taproot as a consensual calibration, SegWit for strategic shifts, and BIP110 for pre-feature mandatory-signaling failure. A later formal verification effort should model block validity and deterministic deployment state transitions before proving claims about probabilistic convergence.

## 7. Limitations and reproducibility

The event ledger intentionally excludes some early changes and unresolved proposals, and contains mixed types of events. There is no independent raw-header replay yet. The optional local-node utility checks retrieved hash, parent linkage, header proof of work against its declared target, and versionbits counts, but delegates full historical difficulty/consensus rules and active-chain selection to Bitcoin Core. It cannot obtain the BIP110 minority history from a standard BTC node. For that branch obtain archived raw headers from a separately verified source before treating the reported timestamps as audited. No historical economic or pool-adoption dataset was fitted, no causal model is identified, and no Lean proofs are supplied. The simulator is small, CPU-only, and requires only Python, NumPy and SciPy. See README and the saved outputs.

## References

1. Bitcoin Optech, Soft fork activation. https://bitcoinops.org/en/topics/soft-fork-activation/
2. Bitcoin.org, Some Miners Generating Invalid Blocks, 2015-07-04. https://bitcoin.org/en/alert/2015-07-04-spv-mining
3. BIP9. https://github.com/bitcoin/bips/blob/master/bip-0009.mediawiki
4. BIP90. https://github.com/bitcoin/bips/blob/master/bip-0090.mediawiki
5. BIP91. https://github.com/bitcoin/bips/blob/master/bip-0091.mediawiki
6. BIP148. https://github.com/bitcoin/bips/blob/master/bip-0148.mediawiki
7. BIP30. https://bitcoin.org/bip/30/
8. BIP341. https://bitcoin.org/bip/341/
9. BIP110 and changelog. https://github.com/bitcoin/bips/blob/master/bip-0110.mediawiki
10. Bitcoin Core 0.21.1 release. https://bitcoincore.org/en/releases/0.21.1/
11. BIP50, March 2013 Chain Fork Post-Mortem. https://bitcoin.org/bip/50/
12. Notland, Nowostawski, Li (2023), An Empirical Study on Governance in Bitcoin's Consensus Evolution. https://arxiv.org/abs/2305.04079
13. Learn Me A Bitcoin, SegWit signaling table. https://learnmeabitcoin.com/beginners/guide/segwit/
14. Learn Me A Bitcoin, Taproot signaling table. https://learnmeabitcoin.com/technical/upgrades/taproot/
15. The Block, BIP110 minority chain, 2026-08-08. https://www.theblock.co/news/ecosystems/2026-08-08-bitcoins-bip-110-supporters-split-onto-minority-chain-as-main-network-pulls-ahead-411213
16. BIP110 network reference, branch history (participant source). https://bitcoinbip110.org/history/
17. Farside Investors, A complete history of Bitcoin's consensus forks (2017). https://farside.co.uk/bitcoins-consensus-forks/
18. BIP42, A finite monetary supply for Bitcoin. https://bitcoin.org/bip/42/

URLs accessed 2026-12-04. Mutable references require commit/snapshot pinning in a publication-quality replication.
