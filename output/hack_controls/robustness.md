# Crypto hacks — control-ROI seed robustness

The single-control sweep run across seeds [0, 1, 2, 3, 4, 5, 6, 7], reporting per chain the fraction of seeds on which it drains at baseline and on which each control breaks it. A rate of 0 or 1 is structural (seed-independent); anything between is seed-dependent.

| case | baseline live | anti-phishing entry | clear-signing | device integrity |
|---|---|---|---|---|
| Bybit | 100% | 100% | 100% | 100% |
| Ronin Network | 100% | 100% | 0% | 100% |
| Coincheck | 100% | 100% | 0% | 100% |
| DMM Bitcoin | 100% | 100% | 100% | 100% |
| WazirX | 100% | 100% | 100% | 100% |
| Radiant Capital | 100% | 100% | 100% | 100% |
| BitPay | 100% | 100% | 100% | 0% |
| Ledger Connect Kit | 100% | 100% | 100% | 100% |
| Twitter Bitcoin scam | 100% | 100% | 0% | 100% |

**All control-break results are structural (0% or 100% across seeds)** and every chain drains at baseline on every seed, so the ROI table is not an artifact of a single seed — it is entailed by the model's gating.
