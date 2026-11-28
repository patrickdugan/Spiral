// Payment proofs for the fiat leg of a peer-to-peer bitcoin trade.
//
// A proof is a BIP340 signature over a canonical payment record by the key of whoever can see the
// payment: the payment network itself, a zkTLS notary that watched the payer's bank session, or a
// chain watcher for a stablecoin transfer. The model does not distinguish them beyond the label; the
// trust assumption differs (see the design note) and the check does not. A reversal notice is a
// second signed record by the same key, naming the proof it reverses.
//
// The check that matters is judgeProof: a proof releases a trade only if it is signed by the key
// registered for the trade's payment method, names this trade, pays at least the agreed amount in the
// agreed currency to the seller's registered account, comes FROM the buyer's registered account, and
// is dated before the payment deadline. Every clause closes a known scam: forged screenshots
// (signature), replayed receipts (trade id), short payment, wrong account, triangulation through a
// victim's account (payer), and late payment.

import { hashCanonical } from "./ark_cash.ts";
import { schnorrSign, schnorrVerify, sha256, hex, unhex, type Key } from "./schnorr.ts";

export const BLOCKS_PER_DAY = 144;

/** How the fiat leg can be evidenced. "none" means nothing a machine can check: cash, gift cards. */
export type Evidence = "network_signed" | "zktls" | "chain" | "none";

export interface PaymentMethod {
  readonly id: string;
  readonly evidence: Evidence;
  /** Blocks after payment during which the payer can reverse it. Fixture values; see the design note. */
  readonly reversalBlocks: number;
}

/** Fixture catalog. Windows are typical published maxima rounded to days, not measurements. */
export const METHODS: Readonly<Record<string, PaymentMethod>> = {
  stablecoin: { id: "stablecoin", evidence: "chain", reversalBlocks: 0 },
  instant_transfer: { id: "instant_transfer", evidence: "zktls", reversalBlocks: 0 },
  bank_transfer: { id: "bank_transfer", evidence: "zktls", reversalBlocks: 60 * BLOCKS_PER_DAY },
  card: { id: "card", evidence: "network_signed", reversalBlocks: 120 * BLOCKS_PER_DAY },
  wallet_app: { id: "wallet_app", evidence: "network_signed", reversalBlocks: 180 * BLOCKS_PER_DAY },
  gift_card: { id: "gift_card", evidence: "none", reversalBlocks: 0 },
};

export const reversible = (m: PaymentMethod): boolean => m.reversalBlocks > 0;

/** Accounts are referred to by a salted hash, so a proof names accounts without revealing them. */
export const accountRef = (method: string, account: string, salt: string): string =>
  hex(sha256(`p2p-account|${method}|${salt}|${account}`));

export interface Payment {
  readonly method: string;
  readonly trade: string;
  readonly amount: number;   // minor units
  readonly currency: string;
  readonly payee: string;    // accountRef
  readonly payer: string;    // accountRef
  readonly at: number;       // block height
}

export interface Proof { readonly payment: Payment; readonly signer: string; readonly sig: string }
export interface Reversal { readonly method: string; readonly proof: string; readonly at: number; readonly signer: string; readonly sig: string }

export const proofId = (p: Proof): string => hashCanonical(p.payment);
const paymentMessage = (p: Payment): Buffer => unhex(hashCanonical({ v: "p2p-payment-v1", ...p }));
const reversalMessage = (r: Omit<Reversal, "signer" | "sig">): Buffer => unhex(hashCanonical({ v: "p2p-reversal-v1", ...r }));

export const signProof = (payment: Payment, key: Key): Proof =>
  ({ payment, signer: key.x, sig: hex(schnorrSign(paymentMessage(payment), key.d)) });

export const signReversal = (method: string, proof: string, at: number, key: Key): Reversal =>
  ({ method, proof, at, signer: key.x, sig: hex(schnorrSign(reversalMessage({ method, proof, at }), key.d)) });

/** Proof-signing key per payment method: the registry a market publishes. */
export type SignerRegistry = ReadonlyMap<string, string>;

export const verifyProofSig = (p: Proof, signers: SignerRegistry): boolean =>
  signers.get(p.payment.method) === p.signer && schnorrVerify(paymentMessage(p.payment), unhex(p.signer), unhex(p.sig));

export const verifyReversal = (r: Reversal, signers: SignerRegistry): boolean =>
  signers.get(r.method) === r.signer &&
  schnorrVerify(reversalMessage({ method: r.method, proof: r.proof, at: r.at }), unhex(r.signer), unhex(r.sig));

/** What a proof must match: the trade's terms as both peers agreed them when the trade was taken. */
export interface Terms {
  readonly trade: string;
  readonly method: string;
  readonly amount: number;
  readonly currency: string;
  readonly payee: string;
  readonly payer: string;
  readonly payBy: number;
}

export type Verdict =
  | "ok" | "unknown_signer" | "bad_signature" | "wrong_method" | "wrong_trade" | "short"
  | "wrong_currency" | "wrong_payee" | "third_party_payer" | "late";

export function judgeProof(t: Terms, p: Proof, signers: SignerRegistry): Verdict {
  if (signers.get(p.payment.method) !== p.signer) return "unknown_signer";
  if (!verifyProofSig(p, signers)) return "bad_signature";
  const x = p.payment;
  if (x.method !== t.method) return "wrong_method";
  if (x.trade !== t.trade) return "wrong_trade";
  if (x.currency !== t.currency) return "wrong_currency";
  if (x.amount < t.amount) return "short";
  if (x.payee !== t.payee) return "wrong_payee";
  if (x.payer !== t.payer) return "third_party_payer";
  if (x.at > t.payBy) return "late";
  return "ok";
}

/** The payment network, simulated: balances by account, signed proofs, reversals inside the window. */
export class PaymentNetwork {
  readonly method: PaymentMethod;
  readonly key: Key;
  private readonly balances = new Map<string, number>();
  private readonly proofs = new Map<string, Proof>();
  private readonly reversed = new Set<string>();

  constructor(method: PaymentMethod, key: Key) {
    if (method.evidence === "none") throw new Error(`${method.id} produces no evidence`);
    this.method = method;
    this.key = key;
  }

  fund(account: string, amount: number): void { this.balances.set(account, this.balance(account) + amount); }
  balance(account: string): number { return this.balances.get(account) ?? 0; }

  pay(p: Omit<Payment, "method">): Proof {
    if (this.balance(p.payer) < p.amount) throw new Error("insufficient funds");
    this.balances.set(p.payer, this.balance(p.payer) - p.amount);
    this.fund(p.payee, p.amount);
    const proof = signProof({ method: this.method.id, ...p }, this.key);
    this.proofs.set(proofId(proof), proof);
    return proof;
  }

  /** The payer claws the payment back. Only inside the window, once, and the payee's balance may go negative. */
  reverse(id: string, at: number): Reversal {
    const p = this.proofs.get(id);
    if (!p) throw new Error("unknown proof");
    if (this.reversed.has(id)) throw new Error("already reversed");
    if (at > p.payment.at + this.method.reversalBlocks) throw new Error("reversal window closed");
    this.reversed.add(id);
    this.balances.set(p.payment.payee, this.balance(p.payment.payee) - p.payment.amount);
    this.fund(p.payment.payer, p.payment.amount);
    return signReversal(this.method.id, id, at, this.key);
  }
}
