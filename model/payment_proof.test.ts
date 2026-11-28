import { test } from "node:test";
import assert from "node:assert/strict";
import { keyFromSeed } from "./schnorr.ts";
import {
  METHODS, PaymentNetwork, accountRef, judgeProof, proofId, signProof, verifyReversal, type Terms, type SignerRegistry,
} from "./payment_proof.ts";

const net = new PaymentNetwork(METHODS.bank_transfer!, keyFromSeed("bank-notary"));
const signers: SignerRegistry = new Map([["bank_transfer", net.key.x]]);
const seller = accountRef("bank_transfer", "DE00 SELLER", "s1");
const buyer = accountRef("bank_transfer", "DE00 BUYER", "b1");
const victim = accountRef("bank_transfer", "DE00 VICTIM", "v1");
for (const a of [buyer, victim]) net.fund(a, 1_000_000);
const terms: Terms = { trade: "t1", method: "bank_transfer", amount: 50_000, currency: "EUR", payee: seller, payer: buyer, payBy: 100 };
const pay = (over: Partial<{ trade: string; amount: number; currency: string; payee: string; payer: string; at: number }> = {}) =>
  net.pay({ trade: "t1", amount: 50_000, currency: "EUR", payee: seller, payer: buyer, at: 10, ...over });

test("judgeProof accepts exactly the agreed payment and names the scam each clause closes", () => {
  assert.equal(judgeProof(terms, pay(), signers), "ok");
  assert.equal(judgeProof(terms, pay({ amount: 60_000 }), signers), "ok"); // overpayment is the payer's problem
  assert.equal(judgeProof(terms, pay({ trade: "t0" }), signers), "wrong_trade");          // replayed receipt
  assert.equal(judgeProof(terms, pay({ amount: 49_999 }), signers), "short");
  assert.equal(judgeProof(terms, pay({ currency: "USD" }), signers), "wrong_currency");
  assert.equal(judgeProof(terms, pay({ payee: buyer }), signers), "wrong_payee");
  assert.equal(judgeProof(terms, pay({ payer: victim }), signers), "third_party_payer");   // triangulation
  assert.equal(judgeProof(terms, pay({ at: 101 }), signers), "late");
});

test("a proof forged by anyone but the registered signer fails, however well it is formed", () => {
  const forger = keyFromSeed("buyer-agent");
  const payment = { method: "bank_transfer", trade: "t1", amount: 50_000, currency: "EUR", payee: seller, payer: buyer, at: 10 };
  assert.equal(judgeProof(terms, signProof(payment, forger), signers), "unknown_signer");
  const spoofed = { ...signProof(payment, forger), signer: net.key.x }; // claims the notary's key
  assert.equal(judgeProof(terms, spoofed, signers), "bad_signature");
  const altered = { ...pay(), payment: { ...pay().payment, amount: 5_000_000 } };
  assert.equal(judgeProof(terms, altered, signers), "bad_signature");
});

test("reversal: inside the window once, signed by the network, and the payee's balance pays for it", () => {
  const before = net.balance(seller);
  const p = pay({ trade: "t2", at: 20 });
  assert.equal(net.balance(seller), before + 50_000);
  assert.throws(() => net.reverse(proofId(p), 20 + METHODS.bank_transfer!.reversalBlocks + 1), /window closed/);
  const r = net.reverse(proofId(p), 30);
  assert.ok(verifyReversal(r, signers));
  assert.equal(verifyReversal({ ...r, proof: "00" }, signers), false);
  assert.equal(net.balance(seller), before);
  assert.throws(() => net.reverse(proofId(p), 31), /already reversed/);
  assert.throws(() => new PaymentNetwork(METHODS.gift_card!, keyFromSeed("x")), /no evidence/);
});
