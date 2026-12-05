# Soft forks as decentralized coordination games
## Iteration 2: incentive feedback, mandatory windows, and evidence-gated activation
2026-12-04 | Research draft, conditional models and historical aggregate evidence

This supplement extends `STUDY.md` (v0.1). The earlier chronology, proof of partial identification, signaling-window replay and fixed-share recovery model are retained. The new contributions are: a deterministic adaptive mining model with an equilibrium theorem; an exact distribution of first incompatible candidates for budgeted mandatory signaling; a second-source BIP110 archive transcription; a probability-mass-conserving policy evaluator and a sensitivity grid. The mathematical and numerical results are conditional on explicit assumptions. They are not estimates of actual economic preferences or recommendations to activate a particular BIP.

## 1. Mandatory windows differ

BIP8 version 1.0.0 permits a maximum of N-k non-signaling blocks during MUST_SIGNAL (N=2016); the next omission is invalid. BIP110 used k=1109 in voluntary windows but required every block in heights 961632..963647 to signal. It was marked Closed on 2026-08-09. Its substantive transaction restrictions did not become active under its original schedule. The final proof-of-work change is outside the scope of the original SHA-256d deployment. BIP8's guarantee of LOCKED_IN is conditional on a branch progressing in height; it provides no upper bound on elapsed time or convergence with other nodes.

Suppose candidate blocks extend a common tip until a forbidden candidate, and each independently omits the signal with probability v=1-s. For allowance L, the first forbidden candidate is the (L+1)st omission. Thus the distribution of its opportunity index T is negative binomial:

    P(T=t) = C(t-1,L) v^(L+1) (1-v)^(t-L-1), t>=L+1.

For a full window, P(T<=N) = P(Bin(N,v)>L). With L=0 it is 1-s^N. The function is monotone decreasing in s, since one can couple Bernoulli omissions using shared uniforms. The unique root for risk tolerance epsilon in (0,1), L<N, solves P(T<=N)=epsilon. For L=0 the root is (1-epsilon)^(1/N). At 99.9% signaling the all-signaling rule's first-conflict probability is ~86.7%. At 98% signaling it is effectively one, whereas a 90% budget (L=201) gives 2.8468e-76 in the iid model. The s required for 1% exposure is 99.999501%, 96.055715%, 91.480760%, 57.551032% for L=0,100,201,907 respectively. These are first forbidden-candidate probabilities, not durable split probabilities. Actual signaling is strategic, may adapt to a mandatory rule, and candidate arrivals need not be independent. See `results/risk_thresholds.csv` and `results/mandatory_exposure.csv`.

## 2. Historical evidence: BIP110

The separate collector bitcoin-forks.org reports an archival Bitcoin node and a Knots node that followed the enforcement branch. Its method page describes matching pool labels against a pinned coinbase dataset, and notes that the Bitcoin node saw fewer fork headers than the Knots vantage. The four complete mainnet periods transcribed in `data/bip110_archive_aggregate.csv` have counts 20,26,51,0 out of 2016 (periods 474–477). Period 477 is the mandatory period. The archive records 2,831 mainnet blocks and 8 minority blocks from last common height 961631 to the last recorded SHA-256d minority block at height 961639. The height gap is 2,823. The minority fraction of recorded blocks is 8/2839 = 0.281789%; this is not a share of cumulative work or total hashpower. The main chain crossed a retarget and the endpoint is selected at the observed branch history boundary. The archive reports all eight minority blocks as Ocean.xyz, and 49 non-signaling mainnet blocks in the mandatory window as Ocean.xyz. A pool label need not identify a common decision maker or mining policy. The four largest pool labels account for 1,400/2,016 = 69.4444% of the mainnet window. Label HHI is 0.14788783, not a measure of ultimate ownership concentration.

Using the fixed observed mainnet sequence of 2016 omissions, the first rejection heights under hypothetical budgets L=0,100,201,907 are 961632,961732,961833,962539 respectively. This is a predicate replay on published aggregates: no behavioral counterfactual or alternate chain outcome is identified. The record is a separate published source corroborating the participant branch-history data in v0.1, not independent retrieval or validation of raw headers by this study. Do not treat the two archive accounts as independent statistical samples. Pin source snapshots and headers before publication. See `archive_analysis.py` and `results/archive_summary.json`.

## 3. Adaptive mining equilibrium

Assume c of total hash is committed to the strict chain and d to the competing permissive chain; m=1-c-d is mobile. Let a in [0,1] be an exogenous relative economic-attractiveness index, beta>=0 a response sensitivity and lambda>=0 an allocation feedback coefficient. Define F(q)=c+m*sigmoid(beta*(2a-1+lambda*(2q-1))). Then F maps [0,1] into [c,1-d]. Since sigmoid'(x)<=1/4, |F'(q)|<=m*beta*lambda/2. If this bound is strictly below one, Banach's theorem gives a unique globally attracting fixed point. The smoothed response (1-r)q+rF(q), for 0<r<=1, is also contractive with bound 1-r+r*m*beta*lambda/2.

For symmetric commitments c=d, a=1/2, set x=q-1/2. The fixed point equation is x=(m/2)*tanh(beta*lambda*x). If m*beta*lambda/2>1, it has exactly three solutions when m>0: zero and two nonzero solutions symmetric about zero. Proof: the RHS minus x has positive derivative at zero, is strictly concave for x>0, and negative at x=m/2. It crosses once on the positive half-interval, with slope less than zero there; odd symmetry supplies the negative solution. The center is repelling and the outer equilibria locally attracting for the iterative map (its derivative is nonnegative and below one at the outer roots). At c=d=.1,beta=8,lambda=1,a=.5, numerical iteration yields strict shares .101356,.5,.898644. An initial share slightly below or above .5 approaches the corresponding outer equilibrium. This illustrates bistability in a stylized game; it is not a calibrated empirical model. A chain can lose market recognition even with considerable hash, and a can depend on expectations, network access, exchanges, and prices; here it is exogenous. BIP50's account of coordinated pool downgrades motivates adaptive hash, without estimating these coefficients.

## 4. Exact stage evaluator

A feature stage has H=144 total discovery opportunities, with forbidden-candidate probability v=(1-e)*r where e is effective enforcement and r is the conditional violation probability among non-enforcers. A mandatory stage has H=2016, with s'=s+(1-s)*compliance, v=1-s' and allowance L as specified by the modeled rule. Compliance is exogenous. In both stages, if no forbidden candidate occurs the stage is cleared. Otherwise the stricter branch begins one equal-work block behind, and subsequent independent discoveries use a deterministic time-since-conflict allocation path q_i. Initial q is e for feature stages and s' for mandatory stages, clipped to the post-conflict committed interval [c,1-d]; q is adjusted every 12 total discoveries with inertia 0.5. These quantities are scenario assumptions, not universal relationships between signaling and branch choice.

For each possible first conflict T=t, let G(j,z) be the hitting probability by discovery j from deficit z, computed by an absorbing DP that evolves probabilities with q_i. The probability of failure to reach a strict-chain work lead of b blocks before the stage horizon is

    U = sum_(t=1)^H P(T=t) * [1 - G(H-t,1+b)].

Thus 1-U is a clearance proxy (no conflict or sufficient lead). The stage models at most one conflict, assumes equal work per block and constant total discoveries, and does not simulate tie-breaks, propagation, retargets, chain-specific height progression or renewed conflicts. A lead is not proof that all economic nodes converge. The horizon in discovery opportunities is deliberately different from accepted blocks. `test_economic.py` enumerates small event sequences to cross-check the first-conflict convolution and nonstationary hitting DP, and compares the constant-path case with v0.1.

## 5. Policy experiments

Seven synthetic paths of s and e over twelve decision epochs, nine policies, 48 cost settings and three work-margin choices are recorded in machine-readable files. There are 63 baseline scenario/policy pairs, 3,024 cost evaluations (336 scenario/cost pairs), and 189 margin evaluations. The paths are inspired by historic phenomena but are not historical estimates, training examples or held-out predictions. The policy names denote mechanism families rather than exact Bitcoin consensus state machines. A window crossing triggers preparation delay; a timeout returns no feature stage; an optional mandatory fallback has one separate stage and one further delay before feature enforcement. The short90 rule uses a fixed three-epoch delay, not Taproot's exact minimum-height logic. The policy evaluator conditions on independent signaling windows and, when used, independent audits at each epoch. It maintains a first-trigger distribution, distinct mandatory and feature unresolved probabilities, a feature-clear proxy and probability of any forbidden candidate across the stages. Probability masses satisfy clear + timeout + uncleared = 1.

The hypothetical audit samples 128 independent representative hashrate-weighted validation behaviors and requires 114 passes. For null enforcement e<=.8, the single-window probability of false clearance is <=0.00470688. The union bound over eight windows is <=0.03765501, below .05; this control does not require independence across windows, but requires valid within-window binomial sampling. It is a design of an evidence requirement, not a claim that an unbiased, verifiable audit of real mining pools exists. Audit-only omits the miner-signal criterion; audit90 requires both. A false-readiness scenario with 97% signaling but slowly improving actual enforcement yields an audit-only timeout probability ~99.91%. Signal95 yields essentially certain conflict in that scenario, with rapid recovery in the model because economic attractiveness is high. This does not reproduce BIP66's actual observed branch behavior; it highlights the need to model repeated conflicts and recovery costs.

In contested_minority, voluntary policies time out. Mandatory fallback has nearly certain conflict and a feature-clear proxy of 0.0007896 at equal work; with a six-block lead requirement it is ~1.9e-22. In tipping_point under force55_all, clearance falls from 76.11% (tie) to 7.99% (six-block lead). In late_near_unanimity, force90_all and force90_budget have equal feature-clear proxies to reported precision (~99.79% at tie) but any-conflict probabilities of ~100% and 35.12%, respectively; the remaining conflict risk comes from the feature stage. The near-unanimity scenario isolates a difference between mandatory rules without changing other parameters.

## 6. Loss and policy uncertainty

For each scenario and policy define expected loss

    J = D * E[delay] + B * P(no feature clearance)
        + C * P(any conflict) + Uc * P(uncleared conflict).

Delay is the start epoch of the feature stage when cleared, otherwise twelve epochs. This is a capped time-to-feature-clearance proxy; it omits within-stage resolution time. A failure to clear costs B whether it comes from timeout or a contested deployment, preventing a failed forced activation from artificially avoiding the failure penalty. Reference costs D=.25, B=3, C=1, Uc=12, urgent costs D=2, B=20, C=1, Uc=12. Costs are dimensionless choices. The sensitivity grid varies D in [.05,.25,1,2], B in [1,3,10,20], and Uc in [3,12,30]. Every policy is compared against the minimum loss for each scenario and cost setting. The minimum maximum regret is signal90 (~28.73), shared to displayed precision with signal95; force55_all and force55_budget have smaller mean regret (~2.71 vs ~3.06 for signal90) under equal scenario/cost weights. Neither quantity is empirical expected utility. No universal ranking follows: cost ranges, path parameters, policies, and work-margin requirement can all change the result. Under both reference and urgent costs, the contested minority case favors voluntary timeout over forced divergence; other cases have different tradeoffs. The urgent migration case does not assume a real cryptographic break or measure the benefit of any concrete migration.

The next model should calibrate real mining policy epochs and custody/exchange decisions, endogenize economic acceptance, handle repeated invalid blocks and block propagation, model difficulty and chain-specific deployment state by height, and derive realistic loss scales from settlement and migration exposures. The value of verification work also belongs in the objective. Test on at least one held-out historical episode. In particular the claim of a universal safe activation policy is outside this study's scope.

## 7. Reproduce and audit

`python -m unittest -v`, `python run_economic.py`, `python archive_analysis.py`. See `README.md`, original study, CSVs, JSON and logs. No APIs, GPU, network or credentials required for these experiments. Raw mainnet/minority header retrieval, pinned references, economic calibration, full Bitcoin consensus-state simulation and Lean formalization remain outstanding. No repo has been changed by this package. The previous aggregate data are retained as prior curated inputs. There is no novelty claim for the elementary mathematics.

## References added in v0.2

- BIP8, version bits with lock-in by height, version 1.0.0: https://github.com/bitcoin/bips/blob/master/bip-0008.mediawiki
- BIP9: https://github.com/bitcoin/bips/blob/master/bip-0009.mediawiki
- BIP110, version 1.0.1 and changelog: https://github.com/bitcoin/bips/blob/master/bip-0110.mediawiki
- BIP50 post-mortem: https://bitcoin.org/bip/50/
- Bitcoin fork archive: https://bitcoin-forks.org/
- Archive methodology: https://bitcoin-forks.org/methods.html
- BIP110 branch technical reference: https://github.com/Bitcoin-BIP110/bitcoinbip110.github.io/blob/main/technicals/index.html
- Bitcoin Optech history: https://bitcoinops.org/en/topics/soft-fork-activation/

All accessed 2026-12-04. Refer to the v0.1 paper for earlier sources. Source versions and reported figures should be verified against immutable snapshots before publication.
