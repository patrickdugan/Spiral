import { test } from "node:test";
import assert from "node:assert/strict";
import {
  ArkCash, DEFAULT_CASH, G, N, MAX_TAPROOT_PATH_DEPTH, ROLE_CODES,
  blindSign, buildClaim, computeBinding, couponValue, finish, mintVerify, newKeyset, prepare, publicKeyset,
  tapPath, verifyCouponOffline, verifyTapPath, type Coupon, type Role,
} from "./ark_cash.ts";
import { BITVM3_PUBLISHED } from "./escrow.ts";
import { rng } from "./server.ts";

// NOTE: the blind signature, DLEQ and curve arithmetic are real; the round root stands in for the round
// transaction, the proof system is not run, and the referee is the escrow state machine of escrow.ts.

const KEYS = { aspKey: "a".repeat(64), mintKey: "b".repeat(64), challengeKey: "c".repeat(64), utxorefPolicyId: "d".repeat(64) };
const ESCROW = { ...BITVM3_PUBLISHED, delta: DEFAULT_CASH.challengeWindow, feeRate: 10 };

/** Board a leaf and forfeit it into coupons: the honest way a holder gets bearer form. */
function mintCoupons(M: ArkCash, owner: string, value: number): Coupon[] {
  const id = M.board(owner, value);
  const { blinded, pending } = prepare(value);
  return finish(pending, M.leafToCoupons(id, blinded), M.keyset);
}

/** Buy coupons over Lightning: the operator backs them first. */
function buyCoupons(M: ArkCash, value: number): Coupon[] {
  const { blinded, pending } = prepare(value);
  return finish(pending, M.sellCoupons(blinded), M.keyset);
}

test("BDHKE: blind, sign, unblind, verify; the DLEQ holds for the issuer pair and for an offline receiver; tampering fails", () => {
  const ks = newKeyset(1), pk = publicKeyset(ks);
  const { blinded, pending } = prepare(5); // 4 + 1
  const sigs = blinded.map((b) => blindSign(ks, b));
  const coupons = finish(pending, sigs, pk);
  assert.equal(couponValue(coupons), 5);
  assert.deepEqual(coupons.map((c) => c.amount).sort((a, b) => a - b), [1, 4]);
  for (const c of coupons) {
    assert.ok(mintVerify(ks, c), "mint accepts k·H(x) = C");
    assert.ok(verifyCouponOffline(c, pk), "receiver accepts the DLEQ with the public keyset alone");
  }
  const four = coupons.find((c) => c.amount === 4)!;
  assert.equal(verifyCouponOffline(four, publicKeyset(newKeyset(1))), false, "another mint's keyset");
  assert.equal(verifyCouponOffline({ ...four, secret: "not the secret" }, pk), false, "secret substituted");
  assert.equal(verifyCouponOffline({ ...four, amount: 1 }, pk), false, "amount relabeled: the denomination key does not match");
  assert.equal(mintVerify(ks, { ...four, C: G }), false, "forged signature");
  assert.throws(() => finish(pending, sigs.map((s) => ({ ...s, s: (s.s + 1n) % N })), pk), /DLEQ/);
});

test("offline hand-off: the receiver verifies with the round key alone and redeems later; the spender's retry is a double spend", () => {
  const M = new ArkCash(1_000_000);
  const pk = M.keyset;
  const alice = mintCoupons(M, "alice", 10);
  // Alice hands the coupons to Bob with no mint contact. Bob checks them against the keyset he pinned at round start.
  assert.ok(alice.every((c) => verifyCouponOffline(c, pk)));
  const { blinded, pending } = prepare(10);
  const r = M.swap(alice, blinded);
  assert.ok(r.ok);
  const bob = finish(pending, r.sigs, pk);
  assert.equal(couponValue(bob), 10);
  assert.deepEqual(M.swap(alice, prepare(10).blinded), { ok: false, reason: "double_spend" });
  assert.deepEqual(M.swap(bob, prepare(9).blinded), { ok: false, reason: "conservation" });
  assert.deepEqual(M.swap(bob.slice(0, 1), prepare(bob[0].amount).blinded).ok, true);
  assert.deepEqual(M.couponsToLeaf(bob.slice(0, 1), "bob"), { ok: false, reason: "double_spend" }, "atomic: a failed swap burns nothing, a successful one burns all");
});

test("conservation and the public invariant: every supply move keeps outstanding ≤ reserve, and within a round the two are equal", () => {
  const M = new ArkCash(500);
  const r = rng(11);
  const wallets = new Map<string, Coupon[]>();
  const pick = (n: number) => 1 + Math.floor(r() * n);
  for (let step = 0; step < 14; step++) {
    const who = `h${step % 4}`;
    const held = wallets.get(who) ?? [];
    const op = r();
    if (op < 0.3) wallets.set(who, [...held, ...mintCoupons(M, who, pick(12))]);
    else if (op < 0.5) wallets.set(who, [...held, ...buyCoupons(M, pick(8))]);
    else if (op < 0.7 && held.length) {
      const { blinded, pending } = prepare(couponValue(held));
      const s = M.swap(held, blinded); assert.ok(s.ok);
      wallets.set(who, finish(pending, s.sigs, M.keyset));
    } else if (op < 0.85 && held.length) { assert.ok(M.couponsToLeaf(held, who).ok); wallets.set(who, []); }
    else if (held.length) { assert.ok(M.payLightning(held).ok); wallets.set(who, []); }
    assert.ok(M.invariantHolds(), `step ${step}: outstanding ≤ reserve`);
    assert.ok(M.booksConsistent());
    assert.equal(M.reserve, M.liveLiabilities(), `step ${step}: backed one for one inside a round`);
  }
  const report = M.closeRound();
  assert.equal(report.reserve, report.liveLiabilities);
  assert.equal(report.outstanding, report.issued - report.burned);
  assert.equal(report.expired, 0, "no earlier keyset to expire");
  assert.equal(report.vtxoTreeRoot.length, 64);
});

test("referee: an honest report releases after Δ; an unbacked sale breaks the comparator and one challenger slashes the bond", () => {
  const honest = new ArkCash(1_000);
  mintCoupons(honest, "a", 9); buyCoupons(honest, 6);
  const ok = honest.closeRound();
  const e1 = honest.referee(ok, 100_000, ESCROW);
  assert.equal(e1.disprove(honest.height + 1), false, "nothing to disprove");
  assert.equal(e1.withdraw(honest.height + ESCROW.delta), true);
  assert.equal(e1.state, "released");

  const crook = new ArkCash(1_000);
  mintCoupons(crook, "a", 9);
  crook.misbehave.unbackedSales = true;
  buyCoupons(crook, 6); // 6 sats of coupons with no reserve behind them
  assert.equal(crook.invariantHolds(), false);
  const bad = crook.closeRound();
  assert.equal(bad.liveLiabilities, 15);
  assert.equal(bad.reserve, 9);
  const e2 = crook.referee(bad, 100_000, ESCROW);
  assert.equal(e2.disprove(crook.height + 1), true, "cap > reserve: the input-bound comparator is false");
  assert.equal(e2.state, "slashed");
});

test("off-books issuance: genuine offline, absent from the log, invisible to the comparator; honored, it dilutes silently until a recorded coupon is refused", () => {
  const M = new ArkCash(1_000);
  const eight = mintCoupons(M, "a", 8);
  const { blinded, pending } = prepare(3);
  const hidden = finish(pending, M.issueOffBooks(blinded), M.keyset);
  assert.ok(hidden.every((c) => verifyCouponOffline(c, M.keyset)), "offline, the coupon is indistinguishable from a recorded one");
  assert.ok(hidden.every((c) => M.hiddenIssuanceProof(c)), "with r and the log, the receiver rebuilds B_ and finds it missing");
  assert.ok(eight.every((c) => !M.hiddenIssuanceProof(c)), "a recorded coupon yields no such proof");
  assert.ok(M.invariantHolds(), "the comparator sees only the books");
  const two = buyCoupons(M, 2); // 10 sats recorded and backed
  // The mint honors the hidden coupon. The burn is booked as if a recorded coupon had been redeemed.
  assert.ok(M.couponsToLeaf(hidden, "x").ok);
  assert.ok(M.booksConsistent() && M.invariantHolds(), "nothing in the books moves: this is silent dilution");
  assert.equal(M.reserve, 7, "10 sats of recorded coupons now stand against 7");
  assert.ok(M.couponsToLeaf(two, "b").ok);
  assert.deepEqual(M.couponsToLeaf(eight, "a"), { ok: false, reason: "reserve_short" }, "the run: a genuine, recorded coupon is refused");
  assert.equal(M.liveLiabilities(), 5, "the books say 5 outstanding; the recorded coupons still out are worth 8");
  // Hence the wallet rule: do not accept a coupon whose blinded message is not in the published log.
});

test("keyset lifetime: round n coupons redeem through round n+1 and are dead in n+2; the expired remainder is reported and stays in the reserve", () => {
  const M = new ArkCash(1_000);
  const early = mintCoupons(M, "a", 5);
  const late = mintCoupons(M, "b", 3);
  const r1 = M.closeRound(); // round 2 opens
  assert.equal(r1.outstanding, 8);
  const { blinded, pending } = prepare(5);
  const s = M.swap(early, blinded);
  assert.ok(s.ok, "one round of grace");
  const fresh = finish(pending, s.sigs, M.keyset);
  const r2 = M.closeRound(); // round 3 opens; keyset 1 dies
  assert.deepEqual(M.swap(late, prepare(3).blinded), { ok: false, reason: "dead_keyset" });
  assert.equal(r2.expired, 3, "b's unredeemed 3 sats");
  assert.equal(r2.outstanding, 5, "the swapped 5 now live under keyset 2");
  assert.equal(M.reserve, 8, "the expired float is a buffer in the reserve, not the server's pocket");
  assert.ok(M.reserve >= M.liveLiabilities() + r2.expired);
  assert.ok(M.couponsToLeaf(fresh, "a").ok);
});

test("rug: after a halt every user leaf exits for full value; coupon holders lose exactly the live float, which the report bounds by the reserve", () => {
  const M = new ArkCash(1_000);
  const carol = M.board("carol", 50);               // keeps the vault
  const dave = mintCoupons(M, "dave", 20);           // holds the float
  const erin = mintCoupons(M, "erin", 5);
  const back = M.couponsToLeaf(erin, "erin");         // went back to the vault before the halt
  assert.ok(back.ok);
  const report = M.closeRound();
  assert.equal(report.liveLiabilities, 20);
  M.halt();
  assert.equal(M.exitUnilateral(carol), 50);
  assert.equal(M.exitUnilateral(back.leafId), 5);
  assert.throws(() => M.swap(dave, prepare(20).blinded), /halted/);
  assert.equal(M.liveLiabilities(), 20, "dave's loss");
  assert.equal(M.serverTake(), 20, "and the server's take: the reserve leaf, nothing from the vaults");
  assert.ok(M.serverTake() <= report.reserve);
  // Cash discipline is a wallet policy, not a protocol rule: with a per-holder cap c and h holders the float is ≤ c·h.
  const cap = 25, holders = 1;
  assert.ok(M.liveLiabilities() <= cap * holders);
});

test("prover-shaped claims: the reserve VTXO's tapscript tree carries the keyset, the reserve and last round's books; paths verify; the binding is deterministic and role-sensitive", () => {
  const M = new ArkCash(1_000);
  mintCoupons(M, "a", 7); buyCoupons(M, 4);
  const prior = M.closeRound();
  const leaves = M.reserveLeaves(KEYS);
  assert.equal(leaves.length, 6);
  const reserveLeaf = leaves.find((l) => l.role === "ecash_reserve_leaf")!;
  assert.equal(reserveLeaf.leafCore.keysetId, M.keyset.id);
  assert.equal(reserveLeaf.leafCore.reserveSats, String(M.reserve));
  assert.match(String(leaves.find((l) => l.role === "ecash_coupon_issuance")!.leafCore.policyExpression), new RegExp(prior.issuanceRoot));
  assert.match(String(leaves.find((l) => l.role === "ecash_coupon_redemption")!.leafCore.policyExpression), new RegExp(prior.burnRoot));

  const manifestId = "e".repeat(64);
  const roles = leaves.map((l) => l.role);
  const roots = new Set<string>();
  const bindings = new Set<string>();
  for (const role of roles) {
    const p = tapPath(leaves, role);
    assert.ok(p.path.length <= MAX_TAPROOT_PATH_DEPTH);
    assert.ok(verifyTapPath(p.selectedTapLeafHash, p.path, p.root));
    assert.equal(verifyTapPath(p.selectedTapLeafHash, p.path.slice(1), p.root), false);
    roots.add(p.root);
    const c1 = buildClaim(manifestId, leaves, role, prior.reportHash, prior.reserve, DEFAULT_CASH.challengeWindow);
    const c2 = buildClaim(manifestId, leaves, role, prior.reportHash, prior.reserve, DEFAULT_CASH.challengeWindow);
    assert.deepEqual(c1, c2, "deterministic");
    assert.equal(c1.selectedLeafRoleCode, ROLE_CODES[role]);
    assert.equal(c1.taprootPathSiblings.length, MAX_TAPROOT_PATH_DEPTH, "padded to the Cairo witness depth");
    assert.match(c1.bindingCommitment, /^0x[0-9a-f]+$/);
    bindings.add(c1.bindingCommitment);
  }
  assert.equal(roots.size, 1, "one tapscript root");
  assert.equal(bindings.size, roles.length, "every role binds differently");
  const a = buildClaim(manifestId, leaves, "ecash_reserve_leaf", prior.reportHash, prior.reserve, 144);
  const b = buildClaim(manifestId, leaves, "ecash_reserve_leaf", prior.reportHash, prior.reserve + 1, 144);
  assert.notEqual(a.bindingCommitment, b.bindingCommitment, "amount-sensitive");
});

test("binding commitment: fixed vector, so a change here is a change against the Cairo prover's input format", () => {
  // Inputs are arbitrary 32-byte values; the expected output was cross-checked against
  // UTXO-Ref's computeArkZkMiniscriptBinding on 2026-10-08 (see paper/ark_cash_design.md).
  const v = computeBinding({
    manifestId: "11".repeat(32), taprootRoot: "22".repeat(32), selectedLeafHash: "33".repeat(32),
    taprootPathCommitment: "44".repeat(32), taprootPathFold: 12345n, settlementHash: "55".repeat(32),
    roleCode: 6, amountSats: 100_000, exitDelay: 144,
  });
  assert.equal(typeof v, "bigint");
  assert.ok(v < (1n << 251n) + 17n * (1n << 192n) + 1n);
  assert.equal("0x" + v.toString(16), EXPECTED_BINDING);
});
// Filled in from the cross-check; see the design note.
const EXPECTED_BINDING = "0xc7d93ccccccccccccccccccccccccdce9ff79a";

test("VTXO tree: live leaves of the current round are members; a forfeited leaf, an exited leaf and a stale-round leaf are not", () => {
  const M = new ArkCash(1_000);
  const a = M.board("a", 10);
  const root0 = M.vtxoTreeRoot();
  const b = M.board("b", 4);
  assert.notEqual(M.vtxoTreeRoot(), root0, "the root moves when a leaf is added");
  assert.ok(M.isMember(a) && M.isMember(b) && M.isMember("r1"));
  M.leafToCoupons(a, prepare(10).blinded);
  assert.equal(M.isMember(a), false, "forfeited into the reserve");
  M.closeRound();
  assert.equal(M.isMember(b), false, "a leaf from the previous round needs a refresh");
  assert.ok(M.isMember("r2"), "the rolled reserve is in the new round");
  assert.throws(() => M.leafToCoupons(b, prepare(4).blinded), /refreshed/);
  M.exitUnilateral(b);
  assert.equal(M.userLeaves("b").length, 0);
});
