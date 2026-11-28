# Ark Cash: Chaumian coupons over Ark leaves

*The coupon is the float. The leaf is the vault.*

Design note and executable model, 2026-10-08. The model is `model/ark_cash.ts`, its tests are
`model/ark_cash.test.ts`, and it reuses the escrow of `model/escrow.ts` and the claim format of
UTXO-Ref's Ark ZK miniscript path.

## The cash problem

Cash is a bearer instrument that moves instantly, works offline, and is worth carrying for amounts
too small to settle on-chain. Bitcoin has three near-misses:

- **Chaumian ecash** (Cashu, Fedimint) has the instrument. The issuer holds the money, can print
  more of it than it holds, and nothing on Bitcoin can tell.
- **Ark** has unilateral exit and no bearer instrument. An out-of-round transfer needs the server
  online and hands the receiver the sender's exit path.
- **Lightning** needs channels, inbound liquidity and liveness. It is a wire, not a wallet.

The usual proposal is to make ecash private enough or audited enough that the issuer problem
goes away. It does not go away. This note does something smaller: it puts the ecash instrument on
top of Ark leaves so that the issuer's exposure is public, bounded, and enforceable by the referee
machinery that already exists, and it drops privacy as a goal so that every number the referee
needs is a plain integer.

## The object

```mermaid
flowchart LR
  subgraph round_n["Round n  (one round tx, one VTXO tree)"]
    U1["user leaf<br/>owner key · CSV exit"]
    U2["user leaf"]
    R["reserve leaf  A_n<br/>owner: mint<br/>tapscript carries K_n, A_n,<br/>round n−1 books"]
  end
  C(["coupons<br/>blind sigs under K_n<br/>bearer · offline-verifiable"])
  LN(("Lightning"))
  U1 -- "forfeit leaf → coupons" --> C
  C -- "coupons → new leaf" --> U2
  LN -- "operator sells claims<br/>it already backed" --> C
  C -- "operator fronts invoice,<br/>recovers from reserve" --> LN
  U1 -. "value moves into" .-> R
  R -. "value leaves" .-> U2
```

A round's VTXO tree holds ordinary Ark user leaves and one **reserve leaf** owned by the server
acting as mint. Its value `A_n` is committed on-chain through the round root like any VTXO.

**Coupons** are Cashu-style blind signatures: one key per power-of-two denomination, per round,
with a NUT-12 DLEQ so a receiver can verify a coupon offline against the round's public keyset and
nothing else. Hand-off is a message. No server, no channel, no liveness.

**Supply moves in exactly two ways**, both backed before the coupon exists:

1. A holder forfeits a user leaf into the reserve and receives coupons for its value.
2. The operator sells coupons for a Lightning payment, moving its own capital into the reserve
   first. Lightning never creates supply. That rule closes the unaccountable float that defeats
   every mint proof-of-liabilities scheme, because a Lightning receipt is the one thing no proof can
   see.

**Coupons leave** by swap (new coupons, exact conservation), by conversion into a user leaf in the
current round (the holder's route back to unilateral exit), or by a Lightning payment the operator
fronts and recovers from the reserve.

**At round close** the mint publishes its books: issuance and burn sum-tree roots and totals,
outstanding, the reserve. The next round's reserve VTXO carries those roots, the new keyset id and
the new `A_{n+1}` in its tapscript tree. The round transaction is the on-chain publication of the
previous round's books.

**Keysets live two rounds.** A coupon from round n redeems through round n+1 and is dead in n+2.
The unredeemed remainder is reported as `expired` and stays in the reserve as a buffer. A holder's
exposure to the server is therefore what they hold across two rounds, and nothing else.

## What is enforced, and by what

| Statement | Who checks it | How |
|---|---|---|
| `outstanding ≤ A_n` | the referee | UTXO-Ref's solvency comparator `cap ≤ reserve`, inputs bound to the report hash, bonded in the escrow of `escrow.ts`. Two public integers. No proof verifier on-chain. |
| the reserve leaf holds `A_n` | anyone with the round tx | Merkle path to the round root; `A_n` and the keyset id sit in the `ecash_reserve_leaf` tapscript. |
| last round's books | anyone | roots in the `ecash_coupon_issuance` and `ecash_coupon_redemption` tapscripts; sum trees commit the set and the total together. |
| a coupon is genuine | the receiver, offline | DLEQ under the round key; the denomination key authenticates the amount. |
| no double spend | the mint | nullifier set over `H(secret)`; a failed redemption records nothing. |
| burns ≤ issuance per keyset | anyone | an aggregate check; it fires only once burns exceed recorded issuance, which is the run. |
| off-books issuance | the receiver | valid DLEQ plus non-membership of the rebuilt blinded message in the published issuance log. The coupon carries `r`, so anyone holding it can rebuild `B_`. Any watcher can check it. Script cannot. |
| user leaves survive the server | the owner | `owner_csv_exit`, unchanged from Ark. |

The referee mapping onto UTXO-Ref is one-to-one: the state checkpoint referee is the round report,
the reserve reconciliation referee is `outstanding ≤ A_n`, the solvency referee is the bonded
comparator, the withdrawal queue referee is coupon-to-leaf conversion batched per round, and the
liquidity lease referee plus the programmable Lightning sidecar are the operator-fronted Lightning
leg. The role codes extend UTXO-Ref's table; codes 1 to 5 are unchanged.

| Role | Code | Tapscript shape | Claim amount | Claim settlement hash |
|---|---|---|---|---|
| `cooperative_round` | 1 | `and_v(v:pk(asp),pk(mint))` | | |
| `asp_forfeit_guard` | 3 | `and_v(v:older(F),pk(asp))` | | |
| `utxoref_challenge_publication` | 5 | `and_v(v:pk(ch),sha256(policy))` | | |
| `ecash_reserve_leaf` | 6 | `and_v(v:pk(mint),and_v(v:older(Δ),sha256(H(K_n‖A_n))))` | `A_n` | report hash |
| `ecash_coupon_issuance` | 7 | `and_v(v:pk(ch),sha256(issuanceRoot_{n−1}))` | issued | report hash |
| `ecash_coupon_redemption` | 8 | `and_v(v:pk(ch),sha256(burnRoot_{n−1}))` | burned | report hash |

Six leaves, path depth at most three, which is the Cairo witness depth of the existing prover. The
binding commitment is computed with the same field arithmetic as `ark_zk_miniscript_proof.js`, so a
claim built here is an input to that prover with no circuit change: the role code is a felt in the
fold. Cross-checked on 2026-10-08 against the UTXO-Ref functions on identical inputs: leaf hash
(`deriveLeafHash`), tapscript root and path commitment (`deriveTaprootPathProof`), path fold
(`buildTaprootPathWitness`) and binding commitment (`computeArkZkMiniscriptBinding`) all agree on
the six-leaf reserve tree and on the fixed vector in the tests.

## What fails, and what it costs

| Event | User leaves | Coupon holders | The record |
|---|---|---|---|
| server vanishes | exit unilaterally, full value | lose the live float, at most `A_n` | the last report bounded it |
| public over-issuance | untouched | still redeemable until the run | `outstanding > A_n`: comparator false, bond slashed by one challenger |
| off-books issuance, refused | untouched | the buyer is defrauded and can show it from the log at once | nothing moves |
| off-books issuance, honored | untouched | silent dilution: recorded coupons now exceed the reserve by the honored amount | the books absorb the burn as if recorded; the comparator stays true; the first visible signal is a genuine coupon refused for `reserve_short` |
| server refuses a redemption | untouched | no on-chain recourse for the coupon itself | nothing; this is the trust that remains |
| double-spend attempt | | second redemption rejected, first stands | nullifier set |

Cash discipline is a wallet policy, not a protocol rule: hold coupons like banknotes, convert to a
leaf above a threshold, redeem across the round boundary. With a per-holder cap `c` and `h` holders
the float is at most `c·h` whatever the server does.

## What this does not solve

- **Coupon holders have no unilateral exit.** The coupon is a liability of the server bounded by a
  public reserve, not a UTXO. Giving coupons an exit means verifying a blind signature in Script,
  or a proof of one in a BitVM disprove leaf, or OP_CAT. The earlier conversation covers that
  route; this design deliberately does not depend on it.
- **Off-books issuance is detectable, not slashable, and only at the edge.** The fraud proof is
  elliptic-curve arithmetic plus a log lookup that a receiver performs and Script does not. If the
  mint honors a hidden coupon, the books cannot show it, because a burn is a burn: the comparator
  stays true while recorded coupons quietly exceed the reserve. The defense is a wallet rule, not a
  protocol rule: accept no coupon whose blinded message is missing from the log. Offline
  acceptance is therefore a credit decision for the interval until the wallet next syncs, which is
  what accepting a banknote is.
- **The round root here is a Merkle root**, not a transaction. Nothing is signed or broadcast. The
  proof system is not run. The referee is the escrow state machine with the comparator as its
  statement.
- **Linkability.** The mint sees burn and issue in one swap request. Privacy was not the goal.

## Run

```powershell
node --experimental-strip-types --test "model/ark_cash.test.ts"
```

Ten tests: the blind signature and DLEQ round trip with tampering; offline hand-off and double
spend; conservation and the public invariant under random activity; the referee releasing an honest
report and slashing an unbacked sale; off-books issuance and its detection; keyset lifetime and
expiry; the rug, with leaves exiting and the float lost; prover-shaped claims with verified paths;
a fixed binding vector; VTXO tree membership.

To feed a claim to the UTXO-Ref prover: add the three role names and codes to `ROLE_CODES` in
`bitvm3/utxo_referee/ark_zk_miniscript_proof.js`, give the claim corpus a manifest whose leaf set is
`reserveTapLeaves(...)`, and run the existing `prove_ark_zk_miniscript_snacksack.ps1`. The Cairo
program's path witness and binding fold need no change.
