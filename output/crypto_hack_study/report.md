# Crypto hacks — attack-mechanism study

A curated sample of **20** notable crypto thefts (~$6.0B at time of theft), characterised by the four RTG attack mechanisms. Illustrative, not an exhaustive or dollar-exact census; figures are as-reported and mark-to-market. External aggregates are listed at the end for context.

## Primary cause (dominant mechanism per case)

| mechanism | cases | case share | $M | $ share |
|---|---|---|---|---|
| human_deception | 1 | 5% | 0.1 | 0% |
| signer_manipulation | 6 | 30% | 2087.4 | 35% |
| credential_compromise | 8 | 40% | 2322.0 | 39% |
| technical_exploitation | 5 | 25% | 1543.0 | 26% |

## Chain participation (mechanism appears anywhere in the kill chain)

Catastrophic thefts chain mechanisms, so a case counts under every mechanism in its chain. This is why human deception and credential compromise dominate participation even when the *terminal* act is a signed transfer.

| mechanism | cases | case share | $M | $ share |
|---|---|---|---|---|
| human_deception | 9 | 45% | 3207.5 | 54% |
| signer_manipulation | 6 | 30% | 2087.4 | 35% |
| credential_compromise | 14 | 70% | 4179.5 | 70% |
| technical_exploitation | 9 | 45% | 3323.6 | 56% |

## Signing, multisig, and attribution

- **Blind / spoofed signing**: 5 of 20 cases ($2.1B) — the signer approved a tampered display or payload. Cases: ledger_connectkit, dmm, wazirx, radiant, bybit.
- **Signer-manipulation cases that are blind-signing**: 5 of 6 — deception of the signer, not coercion, is the modern signer-manipulation pattern.
- **Multisig involved**: 7 of 20 cases ($2.9B). Multisig does **not** stop blind-signing: WazirX (3-of-6), Radiant (3-of-11), Bybit (Safe cold wallet) were all multisig drains where a uniform tampered display fooled the quorum.
- **DPRK-attributed**: 9 of 20 cases, 62% of sampled dollars.

## By target type

| target | cases | $M |
|---|---|---|
| bridge | 5 | 1846.0 |
| defi | 4 | 467.6 |
| exchange | 8 | 3537.0 |
| individual | 1 | 100.0 |
| payment_processor | 1 | 1.8 |
| platform | 1 | 0.1 |

## By year

| year | cases | $M |
|---|---|---|
| 2014 | 2 | 451.8 |
| 2016 | 1 | 72.0 |
| 2018 | 1 | 500.0 |
| 2020 | 2 | 280.1 |
| 2021 | 1 | 611.0 |
| 2022 | 4 | 1235.0 |
| 2023 | 4 | 497.6 |
| 2024 | 3 | 585.0 |
| 2025 | 2 | 1720.0 |

## Relevance to the eval

The sample is dominated by **signer manipulation via deception** (blind-signing / spoofed approval) and **credential compromise**, usually *entered* through **human deception** and run by a DPRK actor. Technical exploitation is a large share of *bridge/DeFi* cases but a smaller share of dollars in this sample. This is why the feral-custody family now models a `deceived_signing` objective distinct from coercion and key theft (and applies it to threshold signing, which these multisig drains show is not immune), and a remote software-implant key-exfil channel — see `paper/feral_custody_design.md` and the RTG paper §2.

## External aggregate benchmarks (as reported; scope varies, not reconciled)

- private-key compromise share of stolen value, 2024: **43.8%** (Chainalysis 2025)
- private-key breach share of stolen amount, Q1 2025: **~88%** (Chainalysis (Q1 2025))
- total crypto stolen, 2024: **$2.2B (later revised ~$3.38B)** (Chainalysis)
- total crypto stolen, 2025: **~$3.4B (CertiK $3.35B, SlowMist $2.94B, PeckShield $4.04B incl. scams)** (Chainalysis / CertiK / SlowMist / PeckShield)
- DPRK share of 2025 losses: **~60% (CertiK); 76% of service-level compromises (Chainalysis)** (CertiK / Chainalysis)
- personal-wallet share of stolen value, 2025 vs 2024: **20% vs 44%** (Chainalysis)
- social-engineering share in selected datasets, 2025: **55-65% band (scope varies)** (AMLBot / Sentora / Hacken)
