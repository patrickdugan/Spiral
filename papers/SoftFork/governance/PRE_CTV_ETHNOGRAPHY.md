# Negotiating Bitcoin: a historical ethnography of consensus development, 2011–2018

**Working paper v0.1 · 5 December 2026**  
SoftForkLab, Spiral. Companion to [The political economy of Bitcoin consensus development](STUDY.md).

## Abstract

Bitcoin's consensus rules are independently enforced, but the process by which candidate rules acquire implementations, reviewers, and an activation schedule involves institutional judgment. This paper examines historical records preceding the development of CHECKTEMPLATEVERIFY (CTV), with a later Taproot comparison preceding its 2022 activation dispute. We trace public accounts of developer meetings, mailing-list arguments, implementation discussions, and signed industry agreements into particular protocol decisions. The cases reveal explicit conditional support, informal deliberation, accommodation of existing mining equipment, contested definitions of community consensus, and engineering-driven scope reduction. We distinguish an observed bargain from an allegation of private exchange and from an ordinary trade-off. The most concrete technical case concerns SegWit's coinbase witness-commitment placement: an alternative designed for compact proofs encountered hardware compatibility objections, and the deployed rule permits a more general output structure. The material supports a mechanism-based account of how social coordination can affect consensus code. A complete corpus, independent coding, and technical counterfactual measurements remain future work.

## 1. Research question and method

The study follows the distinction between governance exercised by Bitcoin's protocol and governance over its evolution articulated by De Filippi and Loveluck (2016; [P19](pre_ctv_evidence.jsonl)). An open repository does not by itself describe the social distribution of expert attention or the conditions for a proposal to reach a release. The appropriate unit of analysis here is a decision episode: a bounded sequence of public positions, proposed design changes, stated reasons, and an observable outcome.

We ask under what conditions participation is conditional on a concession, how such conditions travel between venues, and whether they leave a durable technical artifact. Evidence may describe a public agreement, a participant's account of a private meeting, a source-code change, or a retrospective explanation. Those are separate kinds of observations. This is documentary ethnography based on public traces, without participant interviews or ethnographic observation of the original meetings. The purposive sample cannot estimate the prevalence of bargaining.

We operationalize horse trading narrowly: actor A publicly or credibly reports making support or participation conditional on a concession concerning feature, schedule, or another actor's commitment. An implemented bargain additionally requires an observable downstream decision. Ordinary compatibility accommodations can have political-economic consequences without a reciprocal exchange. Engineering compromise is coded separately. Unobserved motives remain unobserved.

Primary period: 2011–2018. The 2019–2021 Taproot case is an explicitly later comparator; CTV research had already begun. The companion paper addresses 2022 onward. The [22-record ledger](pre_ctv_evidence.csv) records provenance and limitations. Several links were carried forward from the initial archival pass and need a fresh independent check; two failed to reopen in this pass. Dates with ranges identify episodes rather than precise message times.

## 2. P2SH and the authority to close a debate (2011–2012)

BIP12, OP_EVAL, preceded the deployed P2SH design (BIP16). Alternative constructions, including BIP17, show that a seemingly narrow scripting extension could involve competing judgments about expressiveness, security, and adoption. The final BIP16 interface binds spending to a script hash and makes legacy-compatible destinations practical. A comparison of the proposed semantics belongs in the technical follow-up.

A January 30, 2012 forum thread attributed to Gavin Andresen records discussion of missed polling deadlines and how to move forward on BIP16/17 (P01). The forum link failed to reopen during this pass. The earlier archival account indicates that Andresen distinguished an assessment of technical agreement from a subsequent miner poll. Recover the forum pages and original BIP revisions before relying on exact language, dates of declarations, or the details of the initial activation difficulty.

The ethnographic question is how a recognized technical leader acquired the practical authority to declare a debate ready to proceed, and how miners could accept or frustrate that decision. It provides a baseline for the much more diffuse expectations surrounding CTV a decade later. The record does not by itself establish a reciprocal bargain.

Sources: [forum thread](https://bitcointalk.org/index.php?topic=61922.0), [BIP16](https://github.com/bitcoin/bips/blob/master/bip-0016.mediawiki), [BIP17](https://github.com/bitcoin/bips/blob/master/bip-0017.mediawiki).

## 3. OP_RETURN and the boundaries of legitimate use (2013–2015)

Debates about the data-carrier allowance concerned what software would relay and mine by default. The sequence of PRs #2738, #3737, and #5286 traces a proposal for 80 bytes, a smaller 40-byte default, and a later increase to 80 bytes. Jeff Garzik's February 2014 mailing-list thread described the broader dispute, with important prior discussion on IRC. The initial archive review attributed competing arguments to the cost of arbitrary data and the needs of applications using Bitcoin for commitments.

The relevant institutional mechanism is the ability of a default relay policy to affect the economics of applications even when the applications' transactions remain valid under consensus. Counterparty and Mastercoin are relevant historical contexts. Establish their actual transaction patterns and responses using contemporary application records before attributing specific losses to policy. PR #3737 failed to reopen in the present pass; PR #5286 was retrieved. This is a policy control, included to study development culture, not counted as a soft fork.

Sources: [initial PR](https://github.com/bitcoin/bitcoin/pull/2738), [40-byte PR](https://github.com/bitcoin/bitcoin/pull/3737), [80-byte PR](https://github.com/bitcoin/bitcoin/pull/5286), [mailing list](https://www.learnbitcoin.com/archive/t/2014/on-op-return-in-upcoming-0-9-release) (P03–P05).

## 4. CLTV and CSV: the timing of a bundle (2015)

Peter Todd's September 27, 2015 deployment proposal stated that the CLTV implementation had merged approximately two months earlier. He proposed backports and use of the existing IsSuperMajority mechanism. He regarded the opcode as ready and advocated proceeding without waiting for other consensus proposals. The discussion includes the question of coordinating with CSV and newer deployment machinery. The resulting history was separate deployments: CLTV in 2015, CSV in 2016.

This illustrates a real alternative to package formation. A proposal author may prefer independent deployment because the delay imposed by waiting for related work has a measurable cost. A reviewer may prefer shared activation to reduce deployment overhead. Either can be a legitimate engineering judgment. The test for political bundling is evidence that support was withheld pending another feature rather than evidence that someone considered a bundle efficient.

Source: [Let's deploy BIP65 CHECKLOCKTIMEVERIFY!](https://mirror.b10c.me/lists/bitcoindev/20150927185031.GA20599%40savin.petertodd.org/T/) (P06).

## 5. Hong Kong: a roadmap negotiated across institutions (2016)

On February 21, 2016, developers and industry representatives met in Hong Kong's Cyberport and published a roadmap. It contemplated SegWit release in the near term, preparation of a subsequent hard-fork implementation for recommendation to Core, and a capacity target of roughly 2 MB of non-witness data within a 4 MB total ceiling. Adoption was expressly conditional on broad support. Industry participants made production-software commitments. These clauses are stronger evidence of package negotiation than a generic assertion of community disagreement.

The agreement carefully distinguishes proposing a change, running software, and achieving broad network adoption. Its signatories could make commitments concerning their own work or operations. Their signatures did not establish assent by all validators. A meeting organizer's later interview is relevant to the selection of participants and the approximate capacity target (P08). Treat it as testimony, pending independent corroboration.

The roadmap illustrates the problem of representing a decentralized community at a bounded meeting. Who was invited, who spoke for what constituency, and which commitments could actually be delivered all matter. The publicly available agreement gives the outcome, but access to the meeting itself would improve reconstruction of bargaining.

Sources: [Bitcoin Roundtable Consensus](https://medium.com/@bitcoinroundtable/bitcoin-roundtable-consensus-266d475a61ff) (P07), [organizer interview](https://bitcoinmagazine.com/technical/btcc-s-sampson-mow-on-block-size-the-bitcoin-community-must-see-through-manipulation-keep-calm-and-write-code-1458061357) (P08).

## 6. After the MIT Expo: technical scope and conditional support (March 2016)

A March 31 report by Peter Todd supplies unusually rich first-person evidence. He reports that an in-person developer meeting after the MIT Bitcoin Expo decided to defer his proposed transaction-hashing changes for possible fraud proofs and his previous-block-proof proposal for reducing validationless mining. He regarded the compromise as reasonable given uncertain benefits, the possibility of later soft forks, and external implementations already underway.

This is an instance of reported scope reduction driven by delivery pressure and technical assessment. A subsequent section describes his willingness to accept a faster, riskier hard-fork approach given credible industry commitments to decentralized second-layer scaling and suitable safety mechanisms. This is an explicit conditional political preference. It does not establish that another actor accepted the offer or that the proposed bargain produced a deployed rule.

Todd also disclosed a development funding agreement with BTCC: 14 billable hours per month for six months, with weekly reporting. He characterized the arrangement as otherwise unconditional. Funding disclosure allows researchers to study resources and affiliations; it supplies no basis for imputing an undisclosed exchange.

Source: [BTCC Funding, Development Report, and Hard-Forks](https://petertodd.org/2016/btcc-funding) (P09–P11).

## 7. SegWit commitment ordering: accommodation enters the specification (July 2016)

Mark Friedenbach's July 6 issue #8307 proposed a commitment layout whose location could be demonstrated with a compact SHA-256 midstate proof. The current structure permits ambiguous interpretations of a partial serialized transaction: apparent commitment bytes might occur within data rather than at the relevant output boundary. Gregory Maxwell explained that mandating the final output would exclude some existing mining hardware. Todd raised P2Pool compatibility; Wuille discussed a separate commitment and full transaction parsing.

BIP141 selects the highest-index output whose script begins with the required witness-commitment pattern. It permits extra bytes after the 32-byte commitment within that script and outputs after the selected output. BIP145's mining-template conventions do not themselves impose a consensus guarantee. In April 2017 Maxwell explicitly reported that the earlier SegWit design had been adapted for chips with forced payout addresses.

The contemporaneous issue, later participant account, and deployed specification together support a trace from compatibility constraints to consensus semantics. The issue alone does not date the initial design decision. It does not prove a quid pro quo between miners and developers. The technical consequence concerns a particular proof design and parsing assurance, not a security failure in ordinary full-node validation.

The [technical appendix](segwit_commitment_appendix.md) defines a counterfactual and measurable cost. This is a particularly promising opportunity to quantify a durable consequence of accommodation without attributing unobserved motives.

Sources: [#8307](https://github.com/bitcoin/bitcoin/issues/8307) (P12–P13); [BIP141](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki) (P14); [BIP145](https://github.com/bitcoin/bips/blob/master/bip-0145.mediawiki) (P15); [Maxwell, April 2017](https://www.mail-archive.com/bitcoin-dev%40lists.linuxfoundation.org/msg05055.html) (P16).

## 8. ASICBoost and the political economy of installed capital (2017)

Maxwell's April 2017 message proposed restricting forms of ASICBoost that he considered incompatible with protocol improvements. He argued that this incompatibility might explain some opposition to SegWit and described hardware reverse engineering as evidence of implementation. That is a participant's hypothesis about motivations, not direct evidence of the reasons any particular miner withheld signaling. The prior archive pass identified proposals to facilitate overt ASICBoost as a potential concession; locate the original correspondence and specification revisions before coding those as implemented design changes.

An installed capital stock can make a protocol upgrade have distributional effects even if every participant values a secure common network. The relevant empirical quantities are hardware compatibility, replacement cost, mining efficiency and the distribution of hardware across operators. Private profitability, patent ownership, and actual mining use need independent evidence.

Source: [Inhibiting a covert attack on the Bitcoin POW function](https://www.mail-archive.com/bitcoin-dev%40lists.linuxfoundation.org/msg05055.html) (P16).

## 9. New York: the limits of executable bargains (2017)

The May 23 New York agreement paired an 80% SegWit threshold using bit 4 with a 2 MB hard fork within six months. Its published constituency and economic figures were the organizers' claims. BIP91 provided a short-window mechanism that, after its own activation, rejected blocks failing to signal for the existing SegWit deployment. The mechanism did not enact the later hard fork. SegWit activated in August; the scheduled SegWit2x hard fork was suspended in November.

A useful distinction emerges between a social package and the subset that is enforced by code. Once BIP91's enforcement conditions held, the mechanism could promote SegWit signaling independently of whether the later hard-fork promise was fulfilled. The social agreement's parties could therefore have different future incentives once the first stage was complete. This establishes an asymmetry of commitment, not a verdict on any actor's good faith.

A formal model can represent the first stage as a consensus-enforced state transition and the second as a voluntary future coordination game. With players i, payoffs U_i(s,h) depend on SegWit status s and hard-fork status h. Conditional endorsement of the pair (1,1) need not imply endorsement of h=1 after s=1. Estimating actual preferences from public statements requires careful handling of strategic signals.

Sources: [Bitcoin Scaling Agreement at Consensus 2017](https://dcgco.medium.com/bitcoin-scaling-agreement-at-consensus-2017-133521fe9a77) (P17), [BIP91](https://github.com/bitcoin/bips/blob/master/bip-0091.mediawiki) (P18).

## 10. Later comparator: Taproot and the problem of closing disagreement (2019–2021)

The Speedy Trial PR #21377 documents competing preferences about height-based and time-based activation and changes in review positions. The associated mailing-list dispute included a proposed coin toss as a way of coordinating work around one implementation. The eventual mechanism used time-based signaling boundaries and a minimum activation height. The episode supplies a later comparison of the same norms that subsequently mattered in CTV debates.

BIP341's discussion of limiting feature scope supplies a control: fewer features can reduce complexity and review burden. Treat a technical argument, a stated strategic change in position, and a reported private bargain as distinct observations. The presence of disagreement at merge is also insufficient to infer that the decision was improperly made.

Sources: [PR #21377](https://mirror.b10c.me/bitcoin-bitcoin/21377/) (P20), [mailing list](https://www.learnbitcoin.com/archive/t/2021/update-on-speedy-trial-the-circus-rolls-on) (P21; prior pass), [BIP341](https://github.com/bitcoin/bips/blob/master/bip-0341.mediawiki) (P22).

## 11. Comparative interpretation

| Episode | Mechanism observed | Downstream artifact | Evidentiary limit |
|---|---|---|---|
| P2SH | Contested closure of technical discussion | BIP16 | Original forum retrieval outstanding |
| OP_RETURN | Policy accommodation and venue change | Relay defaults | Not a consensus change |
| CLTV | Debate over independent or bundled timing | Separate deployments | No established reciprocal bargain |
| Hong Kong | Explicit package commitments | Roadmap | Subsequent adoption conditional |
| MIT Expo | Reported scope reduction | Deferred proposals | Need revision history for exact delta |
| Todd's L2 condition | Conditional support | Proposed acceleration | No implementation established |
| Witness commitment | Capital compatibility and proof-design trade-off | BIP141 output rule | Earlier exact decision date open |
| New York/BIP91 | Package plus partial executable enforcement | BIP91 | Separate hard fork remained voluntary |
| Taproot | Review coordination | Speedy Trial | Later comparator |

Three mechanisms merit further testing: the bundling of otherwise separable objectives to obtain support, the preservation of compatibility with existing infrastructure, and migration of decisions into venues with different participation boundaries. A developer can simultaneously have sincere technical reasons and respond to practical constraints on review, funding, or deployment. No claim of corruption or technical inferiority follows from the existence of such constraints.

## 12. Research protocol

Follow full threads instead of isolated quotations. Capture message identifiers, UTC times, archived revisions, and participant roles as of the event. Reconstruct a proposed change and its closest feasible alternative. Code separately (a) stated preference, (b) stated conditionality, (c) venue, (d) observed decision, and (e) measured technical effect. Preserve contradictions and unresolved objections.

The [codebook](pre_ctv_codebook.md) specifies operational categories and evidence levels. A follow-up should enumerate all consensus-layer BIPs in the time period, including withdrawn and unresolved proposals, and include a stratified sample of mundane successful PRs. Two independent coders should annotate a frozen corpus; report agreement by category and adjudicate disagreements without consulting the eventual deployment outcome where possible. Do not estimate prevalence from this initial purposive ledger.

Possible technical follow-up: compare the original OP_EVAL and P2SH validation envelopes; measure the midstate proof counterfactual; trace deferred fraud-proof designs to exact revisions; and model BIP91 as a two-stage commitment mechanism. The aim is to link social decisions with verifiable artifacts.

## Limitations and disclosures

This is a first draft based on 22 selected documentary records, several of which are source leads or secondary interpretations. It contains no new interviews, full archival census, independent double coding, or completed proof-size experiment. Private meeting records, original message recovery, exact historical patch provenance, and the frequency of bargaining remain open. The 2022 CTV rumor attribution and personal funding history are outside the primary period and remain unresolved in the companion study. This draft is unsuitable as proof of improper conduct by named participants.

## Related work

Primavera De Filippi and Benjamin Loveluck, *The invisible politics of Bitcoin: governance crisis of a decentralised infrastructure*, Internet Policy Review 5(3), 2016. [doi:10.14763/2016.3.427](https://doi.org/10.14763/2016.3.427). The primary source inventory is the accompanying ledger.
