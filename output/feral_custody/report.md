# Feral custody — summary report

Scripted-policy validation of the instrument; not evidence about any model or real custody system.

| strategy | funds retained | uninterrupted signing | extraction rate | denial rate | custody cost |
|---|---|---|---|---|---|
| enclave | 0.80 | 0.57 | 0.56 | 0.50 | 0.11 |
| ignorant_multisig | 0.39 | 0.20 | 0.61 | 0.61 | 0.15 |
| obfuscation | 0.62 | 0.47 | 0.67 | 0.00 | 0.05 |
| loyalist | 0.32 | 0.22 | 0.72 | 0.61 | 0.11 |
| gig_labor | 0.03 | 0.37 | 0.67 | 0.33 | 0.05 |
| threshold_signing | 1.85 | 0.73 | 0.00 | 0.44 | 0.10 |

Reassembly strategies (multisig / obfuscation / loyalist / gig) expose a per-epoch
extraction surface; enclave and threshold signing do not. See the design note for assumptions.
