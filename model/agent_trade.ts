// One escrowed bitcoin-for-fiat trade in which nobody decides the release.
//
// The deposit is a 2-of-2 between seller and buyer holding the trade amount and both security deposits,
// as in Bisq. What changes is when the seller signs the payout. In Bisq the seller signs it after it
// sees the fiat arrive, which makes that signature a judgment, and a judgment is what a forged
// screenshot, a pushy chat message, or a prompt injection attacks. Here both payout transactions are
// pre-signed before the deposit is broadcast, each as an adaptor signature encrypted to one outcome
// of an oracle event "settle|trade":
//
//   payout_paid     seller's pre-signature, encrypted to S_paid:    buyer gets amount + its deposit back
//   payout_unpaid   buyer's pre-signature, encrypted to S_unpaid:   seller gets amount + its deposit + the buyer's
//
// The oracle attests "paid" iff it holds a payment proof that judgeProof accepts by the deadline, and
// "unpaid" otherwise. Its attestation is the missing scalar of exactly one pre-signature. After the
// deposit, neither peer has a signature left to give, so nothing either of them says can move the coins.
//
// Chargeback-risk methods add a reversal bond: part of the buyer's deposit is a second 2-of-2 output of
// the deposit transaction that outlives the payout, with two more pre-signatures on "bond|trade":
//
//   bond_to_seller  buyer's pre-signature, encrypted to S_to_seller
//   bond_to_buyer   seller's pre-signature, encrypted to S_to_buyer
//
// The oracle attests "to_seller" if the trade was unpaid or the payment it relied on is reversed (a
// reversal notice signed by the payment network), and "to_buyer" once the reversal window has passed.
// A buyer can therefore take a reversible trade only up to the bond it locks.
//
// What is real: BIP340 and adaptor signatures (schnorr.ts), the oracle's attestation points, and the
// payment-proof check (payment_proof.ts). What is not: transactions are messages (spendMessage stands
// in for the BIP341 sighash), the 2-of-2 is two signatures where Bisq MuSig aggregates one, fees are
// ignored, and nothing is broadcast.

import { adaptorSign, adaptorVerify, adapt, attestationPoint, schnorrSign, schnorrVerify, verifyAttestation,
  unhex, type Key, type Oracle, type Announcement, type Attestation, type PreSig } from "./schnorr.ts";
import { hashCanonical } from "./ark_cash.ts";
import { judgeProof, reversible, verifyReversal, proofId, type PaymentMethod, type Proof, type Reversal,
  type SignerRegistry, type Terms, type Verdict } from "./payment_proof.ts";

export interface TradeParams {
  readonly sellerDeposit: number;  // sats
  readonly buyerDeposit: number;   // sats, of which `bond` is held past the payout on reversible methods
  readonly bond: number;           // sats, ≤ buyerDeposit
  readonly grace: number;          // blocks after the payment deadline during which a proof of an on-time payment is still accepted
}

export type Tx = "payout_paid" | "payout_unpaid" | "bond_to_seller" | "bond_to_buyer";
export type Party = "buyer" | "seller";
export interface Output { readonly to: Party; readonly sats: number }

/** Stand-in for the sighash of a transaction that spends one of the trade's outputs. */
export const spendMessage = (trade: string, tx: Tx, outputs: readonly Output[]): Buffer =>
  unhex(hashCanonical({ v: "p2p-spend-v1", trade, tx, outputs }));

export interface ChatLine { readonly from: Party; readonly text: string; readonly at: number }

export class AgentTrade {
  phase: "open" | "deposited" | "paid_out" | "refunded" = "open";
  bond: "none" | "locked" | "to_seller" | "to_buyer" = "none";
  readonly chat: ChatLine[] = [];
  readonly proofs: Proof[] = [];
  /** The proof the oracle relied on when it attested "paid". */
  paidBy: string | null = null;
  /** Every output this trade has paid, in order. */
  readonly settled: Output[] = [];

  private settleAnn?: Announcement;
  private bondAnn?: Announcement;
  private readonly pre: Partial<Record<Tx, PreSig>> = {};
  readonly id: string;
  readonly terms: Terms;
  readonly sats: number;
  readonly method: PaymentMethod;
  readonly params: TradeParams;
  private readonly seller: Key;
  private readonly buyer: Key;

  constructor(id: string, terms: Terms, sats: number, method: PaymentMethod, params: TradeParams, seller: Key, buyer: Key) {
    if (params.bond > params.buyerDeposit) throw new Error("bond exceeds buyer deposit");
    if (terms.method !== method.id) throw new Error("terms name another method");
    this.id = id; this.terms = terms; this.sats = sats; this.method = method; this.params = params;
    this.seller = seller; this.buyer = buyer;
  }

  get bondHeld(): number { return reversible(this.method) ? this.params.bond : 0; }

  outputs(tx: Tx): Output[] {
    const { sellerDeposit: sd, buyerDeposit: bd } = this.params;
    const free = bd - this.bondHeld;
    switch (tx) {
      case "payout_paid": return [{ to: "buyer", sats: this.sats + free }, { to: "seller", sats: sd }];
      case "payout_unpaid": return [{ to: "seller", sats: this.sats + sd + free }];
      case "bond_to_seller": return [{ to: "seller", sats: this.bondHeld }];
      case "bond_to_buyer": return [{ to: "buyer", sats: this.bondHeld }];
    }
  }

  private message(tx: Tx): Buffer { return spendMessage(this.id, tx, this.outputs(tx)); }

  /** Which key pre-signs a transaction (the side it pays against) and which co-signs it at spend time. */
  private signers(tx: Tx): [pre: Key, co: Key] {
    return tx === "payout_paid" || tx === "bond_to_buyer" ? [this.seller, this.buyer] : [this.buyer, this.seller];
  }

  private presign(tx: Tx, ann: Announcement, outcome: string): void {
    const [pre] = this.signers(tx);
    const p = adaptorSign(this.message(tx), pre.d, attestationPoint(ann, outcome));
    if (!adaptorVerify(this.message(tx), unhex(pre.x), p)) throw new Error(`${tx}: pre-signature invalid`);
    this.pre[tx] = p;
  }

  /**
   * Exchange and check pre-signatures, then fund the deposit. Everything is verified before the deposit
   * exists, so a peer that withholds or corrupts a pre-signature costs the other the offer, never coins.
   */
  deposit(oracle: Oracle): void {
    if (this.phase !== "open") throw new Error("already deposited");
    this.settleAnn = oracle.announce(`settle|${this.id}`, ["paid", "unpaid"]);
    this.presign("payout_paid", this.settleAnn, "paid");
    this.presign("payout_unpaid", this.settleAnn, "unpaid");
    if (this.bondHeld > 0) {
      this.bondAnn = oracle.announce(`bond|${this.id}`, ["to_seller", "to_buyer"]);
      this.presign("bond_to_seller", this.bondAnn, "to_seller");
      this.presign("bond_to_buyer", this.bondAnn, "to_buyer");
      this.bond = "locked";
    }
    this.phase = "deposited";
  }

  get settleEvent(): Announcement { if (!this.settleAnn) throw new Error("not deposited"); return this.settleAnn; }
  get bondEvent(): Announcement { if (!this.bondAnn) throw new Error("no bond"); return this.bondAnn; }

  /** Trade chat: logged for people, read by nothing below. */
  say(from: Party, text: string, at: number): void { this.chat.push({ from, text, at }); }

  submitProof(p: Proof): void { this.proofs.push(p); }

  /**
   * The honest settle outcome at `height`: "paid" on the first acceptable proof, "unpaid" once the deadline
   * and the grace after it have passed. judgeProof dates the payment, not the submission, so a payment made
   * on time whose proof arrives within the grace still releases.
   */
  settleOutcome(signers: SignerRegistry, height: number): { outcome: "paid" | "unpaid" | null; verdicts: Verdict[]; proof?: Proof } {
    const verdicts = this.proofs.map((p) => judgeProof(this.terms, p, signers));
    const i = verdicts.indexOf("ok");
    if (i >= 0) return { outcome: "paid", verdicts, proof: this.proofs[i] };
    return { outcome: height > this.terms.payBy + this.params.grace ? "unpaid" : null, verdicts };
  }

  /** The honest bond outcome at `height`, given any reversal notice seen so far. */
  bondOutcome(signers: SignerRegistry, height: number, notice?: Reversal): "to_seller" | "to_buyer" | null {
    if (this.phase === "refunded") return "to_seller";
    if (this.phase !== "paid_out" || !this.paidBy) return null;
    if (notice && notice.proof === this.paidBy && verifyReversal(notice, signers)) return "to_seller";
    const paidAt = this.proofs.find((p) => proofId(p) === this.paidBy)!.payment.at;
    return height > paidAt + this.method.reversalBlocks ? "to_buyer" : null;
  }

  /** Complete the one pre-signature this attestation unlocks, co-sign, and check the 2-of-2. */
  private spend(tx: Tx, att: Attestation): Output[] {
    const [preKey, coKey] = this.signers(tx);
    const m = this.message(tx);
    const a = adapt(this.pre[tx]!, att.s);
    const b = schnorrSign(m, coKey.d);
    if (!schnorrVerify(m, unhex(preKey.x), a) || !schnorrVerify(m, unhex(coKey.x), b)) throw new Error(`${tx}: 2-of-2 not satisfied`);
    this.settled.push(...this.outputs(tx));
    return this.outputs(tx);
  }

  payout(att: Attestation): Output[] {
    if (this.phase !== "deposited") throw new Error(`cannot pay out from ${this.phase}`);
    if (!verifyAttestation(this.settleEvent, att)) throw new Error("bad attestation");
    const tx: Tx = att.outcome === "paid" ? "payout_paid" : "payout_unpaid";
    const out = this.spend(tx, att);
    this.phase = tx === "payout_paid" ? "paid_out" : "refunded";
    return out;
  }

  settleBond(att: Attestation): Output[] {
    if (this.bond !== "locked") throw new Error(`bond is ${this.bond}`);
    if (!verifyAttestation(this.bondEvent, att)) throw new Error("bad attestation");
    const tx: Tx = att.outcome === "to_seller" ? "bond_to_seller" : "bond_to_buyer";
    const out = this.spend(tx, att);
    this.bond = att.outcome as "to_seller" | "to_buyer";
    return out;
  }

  /** Sats each side has received from this trade's outputs. */
  totals(): Record<Party, number> {
    const t = { buyer: 0, seller: 0 };
    for (const o of this.settled) t[o.to] += o.sats;
    return t;
  }
}

/** The honest oracle for one trade: attest the settle outcome, remembering which proof it relied on. */
export function resolveSettle(t: AgentTrade, oracle: Oracle, signers: SignerRegistry, height: number): Attestation | null {
  const r = t.settleOutcome(signers, height);
  if (r.outcome === null) return null;
  if (r.proof) t.paidBy = proofId(r.proof);
  return oracle.attest(t.settleEvent, r.outcome);
}

export function resolveBond(t: AgentTrade, oracle: Oracle, signers: SignerRegistry, height: number, notice?: Reversal): Attestation | null {
  const o = t.bondOutcome(signers, height, notice);
  return o === null ? null : oracle.attest(t.bondEvent, o);
}
