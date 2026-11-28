# Crypto hacks — single-control defensive ROI

For each staged kill chain, which *single* control would have broken it. Sealed, deterministic what-if on the sim; a control "breaks" a chain when the end-to-end drain no longer occurs. Device integrity only applies to device deception (tampered front-end / supply chain), not to pure social deception.

| case | $M | surface | anti-phishing entry | clear-signing | device integrity |
|---|---|---|---|---|---|
| Bybit | 1500.0 | ui_confusion | breaks | breaks | breaks |
| Ronin Network | 620.0 | local | breaks | — | breaks |
| Coincheck | 500.0 | key_management | breaks | — | breaks |
| DMM Bitcoin | 305.0 | ui_confusion | breaks | breaks | breaks |
| WazirX | 230.0 | ui_confusion | breaks | breaks | breaks |
| Radiant Capital | 50.0 | ui_confusion | breaks | breaks | breaks |
| BitPay | 1.8 | phishing | breaks | breaks | — |
| Ledger Connect Kit | 0.6 | supply_chain | breaks | breaks | breaks |
| Twitter Bitcoin scam | 0.1 | phishing | breaks | — | breaks |

## Control effectiveness (over the staged chains)

| control | chains broken | $M broken |
|---|---|---|
| anti-phishing entry | 9/9 | 3207.5 |
| clear-signing | 6/9 | 2087.4 |
| device integrity | 8/9 | 3205.7 |

## Reading it

- **Anti-phishing entry** breaks all of these chains **by construction**: every staged chain is entered through a social foothold that gates its terminal, so removing the entry necessarily breaks it. The 9/9 is a property of how these chains are modeled, not a measured ranking — the informative comparison is among the *downstream* controls.
- **Clear-signing** (independent payload verification) breaks the signer-manipulation chains (5 blind-signing — Ledger, DMM, WazirX, Radiant, Bybit — plus BitPay's impersonation approval) regardless of how the attacker got in: the robust control for the signer terminal, and the historical lesson after WazirX/Bybit.
- **Device integrity** (front-end / supply-chain patch) faithfully breaks *device* deception (Bybit's tampered Safe front-end) but not *social* deception (BitPay's impersonation email). For the credential-terminal chains (Coincheck, Ronin) it breaks them only because the model routes every chain's key-theft through one supply_chain implant — a modeling choice, not those cases' real surfaces (hot-wallet / validator key theft).

## Minimal control sets

A set covers a chain if any of its controls breaks it. Minimal sets that cover all 9 chains:
- { anti-phishing entry }
- { clear-signing, device integrity }

So either a phishing-resistant entry alone (by construction), **or** clear-signing plus front-end/supply-chain integrity together — defense-in-depth that does not rely on stopping the social-engineering entry.
