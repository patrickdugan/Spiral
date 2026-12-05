# The political economy of Bitcoin consensus development

## Documentary companion (draft, December 5, 2026)

Research question: how does scarce expert review affect which consensus proposals advance, and how do negotiated changes affect their technical scope? The ledger contains 48 purposively selected records from 2015–2026; it is not a representative corpus or an independent audit.

### CTV, 2020–2022

BIP119 followed several years of development, review meetings, signet experiments and application demonstrations. [BIP submission](https://github.com/bitcoin/bips/pull/875), [implementation PR](https://github.com/bitcoin/bitcoin/pull/21702), [workshops](https://utxos.org/workshops/). Review disputes included security, applications, alternative covenant primitives and the legitimacy of independent activation. The April 2022 Speedy Trial proposal was deferred amid resistance, including discussion of a user-resisted fork. [Rubin's seven theses](https://rubin.io/bitcoin/2022/04/17/next-steps-bip119/); [April 30 discussion](https://www.learnbitcoin.com/archive/t/2022/what-to-do-when-contentious-soft-fork-activations-are-attempted). Calls for personal repercussions are documented. A [2026 retrospective interview](https://bitcoin-takeover.com/transcripts/s17-e22-jeremy-rubin-on-ctv-char-relentless-building-in-an-adversarial-environment/) reports that an intelligence-operative rumor circulated; its original 2022 attribution remains unverified. The extent of personal funding also remains unverified.

Technical review was productive in some cases: a synchronization defect was reported September 23, patched September 30 and independently checked October 7, 2022. Revised October benchmarks led to reconsideration of cache machinery. See the implementation PR. These provide positive controls for objection resolution.

### Matched cases

- CLTV: [2015 deployment discussion](https://mirror.b10c.me/lists/bitcoindev/20150927185031.GA20599%40savin.petertodd.org/T/), including debate about bundling and activation.
- Taproot: [Speedy Trial PR #21377](https://github.com/bitcoin/bitcoin/pull/21377), public changes in reviewer positions and a compromise activation clock. Ordinary engineering trade-offs must be distinguished from political bargaining.
- LNHANCE: [PR #29198](https://github.com/bitcoin/bitcoin/pull/29198), January 2024. Brandon Black reported adding features enabling LN-Symmetry after private feedback about reviewers' willingness to engage. The private messages are unavailable. This is evidence of reported review-driven bundling, not evidence of an improper private bargain.
- OP_CAT: [PR #29247](https://github.com/bitcoin/bitcoin/pull/29247), October 2024 draft conversion following a CoreDev session. Private deliberations are unavailable.
- CTV regtest: [PR #31989](https://github.com/bitcoin/bitcoin/pull/31989), March 2025; code quality and conceptual acceptance discussed separately. [CTV+CSFS letter](https://ctv-csfs.com/).
- Consensus Cleanup: [PR #35793](https://github.com/bitcoin/bitcoin/pull/35793), comparator with distinct security-repair motivation. Automated ACK counts are time-dependent and cannot establish causality.
- [Bitcoin Inquisition](https://www.learnbitcoin.com/archive/t/2022/bitcoin-inquistion-evaluating-soft-forks-on-signet) provides an experimental environment outside mainnet, reducing the circular dependence between implementation access and proof of utility.
- [Priority projects retrospective](https://adamjonas.com/bitcoin-core-priority-projects) documents experiments in allocating scarce review attention.

### Models

For feature set S, reviewer j participates when utility U_j(S) exceeds review cost c_j(S). Effective capacity R(S) = sum_j w_j 1{U_j(S) >= c_j(S)}. A developer can rationally expand S to attract sufficient review even when the added scope increases technical complexity. Technical inferiority requires independent comparative evaluation.

For an independent developer with investment I, additional review/social cost C, activation probability p and value V, expected utility is pV-I-C. The break-even p is (I+C)/V for V>0. This is a hypothesis about incentives, not an estimated financial history.

Track objection resolution latency, specificity, requirement drift and review-driven bundling. A longitudinal corpus should include abandoned proposals, time-varying standards, security urgency, maturity, reviewer availability and independent double coding. Preserve source URLs, dates, evidence type, and limitations. Treat private accounts as testimony. A moving-goalpost claim requires tracing an individual reviewer's initial condition, evidence submitted and subsequent response.

See the evidence ledger for individual observations and source locators. The specific 2022 rumor attribution, personal expenditures, private negotiations and technical inferiority of negotiated changes remain open.
