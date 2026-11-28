import { test } from "node:test";
import assert from "node:assert/strict";
import { ZkRegistry, settledView, attest, verifySvcClaim, nettedServiceWeight, serviceDemandInconsistency, type Verifier, type Attestation, type ServiceStatement } from "./zk_registry.ts";
import { SettledSet, commit, prf, type SettledObject, type Statement, type Witness } from "./registry.ts";
import { Escrow, BITVM3_PUBLISHED, type EscrowParams } from "./escrow.ts";
import { SettlementLedger, type ObjectClass } from "./ledger.ts";
import { benignTrace, coalitionTrace, sample, type Flow } from "./warden.ts";
import { rng } from "./server.ts";

// NOTE: the proof system and the signatures are simulated (see zk_registry.ts and registry.ts). These tests
// witness the registry logic on seeded random cases; "property" below means a loop over seeds, not a proof.

const P: EscrowParams = { ...BITVM3_PUBLISHED, delta: 144, feeRate: 2 };
const OPTIMISTIC: Extract<Verifier, { kind: "optimistic" }> = { kind: "optimistic", bond: 50_000, params: P };
const VERIFIERS: Verifier[] = [{ kind: "trusted" }, OPTIMISTIC];

function claim(root: string, obj: SettledObject, identity: string, v: number, k = obj.authorityKey): [Statement, Witness] {
  return [{ cm: commit(identity), v, nf: prf(k, obj.id), root }, { s: identity, k, obj: { ...obj } }];
}

/** One honest challenger, then Δ: every pending claim is disproved if false and finalized otherwise. No-op under a trusted verifier. */
function resolve(R: ZkRegistry, epoch = R.epoch): void {
  for (const c of R.records(epoch)) if (c.state === "pending") R.disprove(c.nf, epoch);
  R.advance(P.delta);
  for (const c of R.records(epoch)) if (c.state === "pending") R.finalize(c.nf, epoch);
}

const state = (R: ZkRegistry): string => JSON.stringify([R.epoch, R.records(), R.totalWeight(), R.collisions(), R.costs()]);

test("S3 property: over random settled sets and adversarial claim schedules, weight per object is at most its value and coalition weight at most its capital, under either verifier", () => {
  for (const verifier of VERIFIERS) for (let seed = 1; seed <= 25; seed++) {
    const r = rng(seed);
    const int = (n: number) => Math.floor(r() * n);
    const objs: SettledObject[] = Array.from({ length: 2 + int(10) }, (_, i) => ({ id: `o${i}`, value: 1 + int(100_000), authorityKey: `k${seed}-${i}` }));
    const mine = new Set(objs.filter(() => r() < 0.5).map((o) => o.id)); // objects the coalition controls
    const stale = new SettledSet().root();
    const R = new ZkRegistry(verifier);
    const root = R.rotate(objs);
    let valid = 0;
    const claimed = new Set<string>();
    for (let i = 0; i < 200; i++) {
      const o = objs[int(objs.length)]!;
      const key = mine.has(o.id) ? o.authorityKey : "guessed";
      const identity = `id-${int(32)}`;
      const move = int(6);
      const v = move === 1 ? 1 + int(o.value) : move === 2 ? o.value + 1 + int(1_000) : move === 3 ? -o.value : o.value;
      const out = R.submit(...claim(move === 4 ? stale : root, o, identity, v, move === 5 ? "wrong" : key));
      const sound = mine.has(o.id) && (move === 0 || move === 1);
      if (verifier.kind === "trusted") {
        assert.equal(out, sound ? (claimed.has(o.id) ? "duplicate" : "accepted") : "invalid");
        if (sound) { valid += 1; claimed.add(o.id); }
      } else if (move === 3 || move === 4) {
        assert.equal(out, "invalid"); // v and root are public: no game is needed to reject them
      }
    }
    resolve(R);
    assert.equal(R.pending(), 0);
    let capital = 0;
    for (const o of objs) {
      const w = R.weightFor(prf(o.authorityKey, o.id));
      assert.ok(w <= o.value, `object ${o.id}: ${w} > ${o.value}`);
      if (mine.has(o.id)) capital += o.value; else assert.equal(w, 0);
    }
    assert.ok(R.totalWeight() <= capital);
    // Every final claim is on an object the coalition controls: guessed and wrong keys earned nothing.
    const owned = new Set(objs.filter((o) => mine.has(o.id)).map((o) => prf(o.authorityKey, o.id)));
    for (const c of R.records()) {
      if (c.state === "final") assert.ok(owned.has(c.nf));
      assert.deepEqual(Object.keys(c), ["epoch", "cm", "v", "nf", "state"]); // the record is (cm, v, nf) and a clock state: no id, no key
    }
    // §7 item 4 under the trusted verifier: the collision count is exactly the number of duplicated claims.
    if (verifier.kind === "trusted") assert.equal(R.collisions(), valid - claimed.size);
  }
});

test("S3/L3: malformed weights, stale roots, unsettled objects, and wrong keys are rejected, and a rejection is the identity on registry state", () => {
  const o: SettledObject = { id: "utxo:1", value: 1_000, authorityKey: "k1" };
  const ghost: SettledObject = { id: "ghost", value: 10, authorityKey: "k9" };
  const R = new ZkRegistry();
  assert.equal(R.submit(...claim("no-root-yet", o, "x", 1_000)), "invalid");
  const root = R.rotate([o]);
  const before = state(R);
  for (const v of [1_001, 0, -1, -1_000, 0.5, Number.NaN, Number.POSITIVE_INFINITY]) {
    assert.equal(R.submit(...claim(root, o, "x", v)), "invalid", `v=${v}`);
  }
  assert.equal(R.submit(...claim(new SettledSet().root(), o, "x", 1_000)), "invalid"); // stale root
  assert.equal(R.submit(...claim(root, ghost, "y", 10)), "invalid");                    // not in 𝒮_n
  assert.equal(R.submit(...claim(root, o, "z", 1_000, "not-k1")), "invalid");           // key does not satisfy 𝒜_ρ
  assert.equal(state(R), before);
  // A malformed view of 𝒮_n is refused whole: no new epoch, same root.
  assert.throws(() => R.rotate([o, { id: "neg", value: -5, authorityKey: "k" }]), /positive integer/);
  assert.throws(() => R.rotate([o, { ...o, value: 7 }]), /duplicate object id/);
  assert.equal(state(R), before);
  assert.equal(R.root(), root);
  // The public checks need no game: under the optimistic verifier they are rejected at admission, with no bond locked.
  const O = new ZkRegistry(OPTIMISTIC);
  const oroot = O.rotate([o]);
  const obefore = state(O);
  for (const v of [0, -1_000, 0.5, Number.NaN]) assert.equal(O.submit(...claim(oroot, o, "x", v)), "invalid");
  assert.equal(O.submit(...claim(new SettledSet().root(), o, "x", 1_000)), "invalid");
  assert.equal(state(O), obefore);
  assert.throws(() => new ZkRegistry({ kind: "optimistic", bond: -1_249, params: P }));
  assert.throws(() => new ZkRegistry({ kind: "optimistic", bond: 1_000, params: { ...P, delta: 0 } }));
});

test("S3 under a moving set: the registry holds its own root, so a caller-built set, a spent object, and recycled capital add no weight within an epoch, and weight lapses at the next root unless re-claimed", () => {
  const u1: SettledObject = { id: "utxo:1", value: 100, authorityKey: "k1" };
  const u2: SettledObject = { id: "utxo:2", value: 100, authorityKey: "k2" }; // u1 spent into u2: the same 100 under a new id and key
  const R = new ZkRegistry();
  const root0 = R.rotate([u1]);
  // A claimant's own set, with an object it invented: neither its root nor its member is the registry's.
  const forged = new SettledSet();
  forged.add({ id: "forged", value: 1_000_000, authorityKey: "mine" });
  assert.equal(R.submit(...claim(forged.root(), forged.get("forged")!, "att", 1_000_000)), "invalid");
  assert.equal(R.submit(...claim(root0, forged.get("forged")!, "att", 1_000_000)), "invalid");
  // The registry copied its view: editing the caller's object afterwards neither inflates it nor invalidates the true claim.
  const asSettled = { ...u1 };
  u1.value = 1_000_000;
  assert.equal(R.submit(...claim(root0, u1, "c", 1_000_000)), "invalid");
  assert.equal(R.submit(...claim(root0, asSettled, "a", 100)), "accepted");
  u1.value = 100;
  assert.equal(R.submit(...claim(root0, u2, "b", 100)), "invalid"); // settled after root_0
  assert.equal(R.totalWeight(), 100);
  // Next root: u1 is spent, u2 is settled. Epoch-0 weight stays in epoch 0; epoch 1 starts empty (Λ: re-claim at every root).
  const root1 = R.rotate([u2]);
  assert.equal(R.totalWeight(), 0);
  assert.equal(R.totalWeight(0), 100);
  assert.equal(R.submit(...claim(root0, u1, "a", 100)), "invalid"); // stale root
  assert.equal(R.submit(...claim(root1, u1, "a", 100)), "invalid"); // spent object
  assert.equal(R.submit(...claim(root1, u2, "b", 100)), "accepted");
  assert.equal(R.totalWeight(), 100);

  // Property: capital respent through any number of fresh objects and claimed under fresh identities at
  // every opportunity never carries more than its value in any epoch.
  for (const verifier of VERIFIERS) for (let seed = 1; seed <= 15; seed++) {
    const r = rng(seed);
    let gen = 0;
    const fresh = (value: number): SettledObject => ({ id: `u${gen}`, value, authorityKey: `k${seed}-${gen++}` });
    let live = [fresh(40_000), fresh(25_000), fresh(35_000)];
    const Q = new ZkRegistry(verifier);
    for (let epoch = 0; epoch < 6; epoch++) {
      const root = Q.rotate(live);
      const seen = [...live];
      for (let i = 0; i < 20; i++) {
        if (r() < 0.4) { const j = Math.floor(r() * live.length); live[j] = fresh(live[j]!.value); seen.push(live[j]!); }
        for (const o of seen) Q.submit(...claim(root, o, `id-${epoch}-${i}-${o.id}`, o.value));
      }
      resolve(Q, epoch);
      assert.equal(Q.totalWeight(epoch), 100_000);
    }
  }
});

test("S1 with S3: value inside a pending settlement event is claimable by no one, and at the destination only at a root taken after its clock fires; channel balances are not in the settled set", () => {
  const L = new SettlementLedger();
  L.fund("U", "alice", 1_000_000);
  const accounts = (["U", "C", "V", "E"] as ObjectClass[]).map((cls) => ({ cls, holder: "alice", authorityKey: `k-${cls}` }));
  L.initiate({ id: "board", from: { cls: "U", holder: "alice" }, to: { cls: "V", holder: "alice" }, amount: 400_000, fee: 200, clock: { kind: "round", roundId: "r1" } });
  const R = new ZkRegistry();
  let view = settledView(L, accounts);
  let root = R.rotate(view);
  assert.deepEqual(view.map((o) => [o.id, o.value]), [["U:alice", 599_800]]);
  // ℓ^U still reads 1,000,000 while the event is pending; the held part is not claimable at the source...
  assert.equal(R.submit(...claim(root, { id: "U:alice", value: 1_000_000, authorityKey: "k-U" }, "a", 1_000_000)), "invalid");
  // ...and a declared, unsettled VTXO is not claimable at the destination.
  assert.equal(R.submit(...claim(root, { id: "V:alice", value: 400_000, authorityKey: "k-V" }, "a", 400_000)), "invalid");
  assert.equal(R.submit(...claim(root, view[0]!, "a", 599_800)), "accepted");
  L.confirmRound("r1");
  L.settle("board");
  L.initiate({ id: "fund", from: { cls: "U", holder: "alice" }, to: { cls: "C", holder: "alice" }, amount: 100_000, fee: 300, clock: { kind: "confirmations", required: 3 } });
  L.advance(3);
  L.settle("fund");
  view = settledView(L, accounts);
  root = R.rotate(view);
  for (const o of view) assert.equal(R.submit(...claim(root, o, `a-${o.id}`, o.value)), "accepted");
  assert.equal(R.submit(...claim(root, { id: "C:alice", value: 100_000, authorityKey: "k-C" }, "a-c", 100_000)), "invalid"); // §4.4
  assert.equal(R.totalWeight(), L.snapshot().holdings - L.balance("C", "alice"));

  // Property: over random ledger histories, with every holder claiming both its full balance and its
  // available balance at every root, total weight is exactly settled-minus-held outside class C.
  for (let seed = 1; seed <= 20; seed++) {
    const r = rng(seed);
    const int = (n: number) => Math.floor(r() * n);
    const M = new SettlementLedger();
    const holders = ["a", "b", "c"];
    const accts = holders.flatMap((holder) => (["U", "C", "V", "E"] as ObjectClass[]).map((cls) => ({ cls, holder, authorityKey: `k-${cls}-${holder}` })));
    for (const h of holders) M.fund("U", h, 1_000_000);
    const Q = new ZkRegistry();
    for (let step = 0; step < 60; step++) {
      const from = accts[int(accts.length)]!;
      const to = accts[int(accts.length)]!;
      try {
        M.initiate({ id: `e${step}`, from: { cls: from.cls, holder: from.holder }, to: { cls: to.cls, holder: to.holder }, amount: 1 + int(300_000), fee: int(500), clock: { kind: "confirmations", required: 1 + int(6) } });
      } catch { /* a rejected initiation is the identity (S1/L3) */ }
      M.advance(int(3));
      for (const ev of M.pending()) if (M.clockFired(ev) && r() < 0.7) { if (r() < 0.9) M.settle(ev.id); else M.abort(ev.id); }
      if (step % 5 !== 0) continue;
      const v = settledView(M, accts);
      const rt = Q.rotate(v);
      for (const a of accts) {
        const id = `${a.cls}:${a.holder}`;
        if (M.balance(a.cls, a.holder) > 0) Q.submit(...claim(rt, { id, value: M.balance(a.cls, a.holder), authorityKey: a.authorityKey }, `${id}-full`, M.balance(a.cls, a.holder)));
        const o = v.find((x) => x.id === id);
        if (o) Q.submit(...claim(rt, o, id, o.value));
      }
      const s = M.snapshot();
      const channel = holders.reduce((x, h) => x + M.available("C", h), 0);
      assert.equal(Q.totalWeight(), s.holdings - s.held - channel);
    }
  }
});

test("S4 for claims: under the optimistic verifier a false claim carries no weight while its clock runs, is slashed by one honest challenger at a cost independent of weight and bond, and releases its nullifier", () => {
  const big: SettledObject = { id: "utxo:big", value: 10_000_000_000, authorityKey: "kb" };
  const small: SettledObject = { id: "utxo:small", value: 10, authorityKey: "ks" };
  const fees: number[] = [];
  for (const bond of [1_000, 1_000_000_000]) for (const target of [big, small]) {
    const R = new ZkRegistry({ kind: "optimistic", bond, params: P });
    const root = R.rotate([big, small]);
    // A claimant without the key asserts the object anyway.
    assert.equal(R.submit(...claim(root, target, "thief", target.value, "guessed")), "pending");
    assert.equal(R.totalWeight(), 0);
    assert.throws(() => R.allocate(1_000), /pending/); // no weight is paid on a claim whose clock has not fired
    R.advance(20);
    assert.ok(R.disprove(prf("guessed", target.id)));
    assert.equal(R.costs().slashed, bond);
    fees.push(R.costs().challengerFees);
    R.advance(P.delta);
    assert.equal(R.finalize(prf("guessed", target.id)), false); // a slashed claim cannot become final
    assert.equal(R.disprove(prf("guessed", target.id)), false);  // nor be slashed twice
    assert.equal(R.costs().slashed, bond);
    assert.equal(R.totalWeight(), 0);
    assert.equal(R.allocate(1_000).size, 0);
  }
  assert.ok(fees.every((f) => f === BITVM3_PUBLISHED.disproveVb * P.feeRate));

  // Griefing with a known nullifier: a false statement carrying the owner's nf reserves it until it is slashed.
  const R = new ZkRegistry(OPTIMISTIC);
  const root = R.rotate([small]);
  const nf = prf(small.authorityKey, small.id);
  const [st, w] = claim(root, small, "griefer", small.value, "guessed");
  assert.equal(R.submit({ ...st, nf }, w), "pending");
  assert.equal(R.submit(...claim(root, small, "owner", small.value)), "duplicate");
  assert.ok(R.disprove(nf));
  assert.equal(R.submit(...claim(root, small, "owner", small.value)), "pending");
  resolve(R);
  assert.equal(R.weightFor(nf), small.value);
  assert.deepEqual([...R.allocate(1_000).keys()], [commit("owner")]);
});

test("S4 for claims: a true claim cannot be disproved and is final only after Δ; transitions are fixed; with no honest challenger a false claim becomes final, which is the assumption and not a defect", () => {
  const o: SettledObject = { id: "vtxo:7", value: 20_000, authorityKey: "k7" };
  const nf = prf(o.authorityKey, o.id);
  const R = new ZkRegistry(OPTIMISTIC);
  const root = R.rotate([o]);
  R.advance(10);
  assert.equal(R.submit(...claim(root, o, "owner", 20_000)), "pending");
  assert.equal(R.submit(...claim(root, o, "owner-2", 20_000)), "duplicate"); // a pending claim already holds the nullifier
  R.advance(50);
  assert.equal(R.disprove(nf), false);
  assert.equal(R.finalize(nf), false);
  assert.equal(R.weightFor(nf), 0);
  R.advance(P.delta - 51);
  assert.equal(R.finalize(nf), false); // one block short of Δ
  R.advance(1);
  assert.ok(R.finalize(nf));
  assert.equal(R.weightFor(nf), 20_000);
  assert.equal(R.finalize(nf), false); // no second finalization
  assert.equal(R.disprove(nf), false); // nothing left to disprove
  assert.equal(R.submit(...claim(root, o, "owner-3", 20_000)), "duplicate");
  assert.equal(R.costs().operatorFees, BITVM3_PUBLISHED.assertVb * P.feeRate);
  assert.equal(R.costs().capitalBlocks, OPTIMISTIC.bond * P.delta);
  assert.equal(R.costs().slashed, 0);
  assert.throws(() => R.advance(-1));
  // A claim of an earlier epoch still resolves after the root moves, and counts only in its own epoch.
  const late = new ZkRegistry(OPTIMISTIC);
  const r0 = late.rotate([o]);
  late.submit(...claim(r0, o, "owner", 20_000));
  late.rotate([o]);
  late.advance(P.delta);
  assert.ok(late.finalize(nf, 0));
  assert.deepEqual([late.totalWeight(0), late.totalWeight(1)], [20_000, 0]);
  // Zero honest challengers (safeUnderChallengers(0) is false): the false claim is paid.
  const unsafe = new ZkRegistry(OPTIMISTIC);
  const ur = unsafe.rotate([o]);
  unsafe.submit(...claim(ur, o, "thief", 20_000, "guessed"));
  unsafe.advance(P.delta);
  assert.ok(unsafe.finalize(prf("guessed", o.id)));
  assert.equal(unsafe.totalWeight(), 20_000);
});

test("L4 with S3 property: identity splitting and object splitting leave coalition payout invariant up to floor, and the integer pool is never over-allocated, under either verifier", () => {
  for (const verifier of VERIFIERS) for (let seed = 1; seed <= 10; seed++) {
    const r = rng(seed);
    const a = 1 + Math.floor(r() * 1_000_000);
    const b = 1 + Math.floor(r() * 1_000_000);
    const pool = 1 + Math.floor(r() * 1_000_000_000);
    const B: SettledObject = { id: "u:b", value: b, authorityKey: "kb" };
    const payout = (objs: SettledObject[], identities: number): number => {
      const R = new ZkRegistry(verifier);
      const root = R.rotate([...objs, B]);
      // Every identity tries every coalition object; each object lands once.
      for (let i = 0; i < identities; i++) for (const o of objs) R.submit(...claim(root, o, `a-${i}-${o.id}`, o.value));
      R.submit(...claim(root, B, "b", b));
      resolve(R);
      const alloc = R.allocate(pool);
      const total = [...alloc.values()].reduce((s, x) => s + x, 0);
      assert.ok(total <= pool && pool - total <= objs.length); // floor remainder, to no one
      assert.equal(alloc.get(commit("b")), Number((BigInt(pool) * BigInt(b)) / BigInt(a + b)));
      return total - alloc.get(commit("b"))!;
    };
    const whole = payout([{ id: "u:a", value: a, authorityKey: "ka" }], 1);
    for (const m of [2, 8, 32]) assert.equal(payout([{ id: "u:a", value: a, authorityKey: "ka" }], m), whole);
    // Splitting the capital itself into j objects under j identities never gains, and loses at most the floors.
    for (const j of [2, 5]) {
      if (a < j) continue;
      const parts = Array.from({ length: j }, (_, i) => ({ id: `u:a${i}`, value: Math.floor(a / j) + (i < a % j ? 1 : 0), authorityKey: `ka${i}` }));
      const split = payout(parts, j);
      assert.ok(split <= whole && whole - split < j, `split ${split} vs whole ${whole}`);
    }
  }
});

test("§6.4 nullifier-collision statistic: exactly zero under honest claims, and it counts every duplicate from 1 to 32 identities (§7 item 4)", () => {
  const honest: SettledObject[] = Array.from({ length: 10 }, (_, i) => ({ id: `h${i}`, value: 1_000 + i, authorityKey: `kh${i}` }));
  const source: SettledObject = { id: "source", value: 5_000, authorityKey: "ksrc" };
  for (const verifier of VERIFIERS) for (const m of [1, 2, 4, 8, 16, 32]) {
    const R = new ZkRegistry(verifier);
    const root = R.rotate([...honest, source]);
    for (const o of honest) R.submit(...claim(root, o, `honest-${o.id}`, o.value));
    assert.equal(R.collisionRate(), 0);
    for (let i = 0; i < m; i++) R.submit(...claim(root, source, `sybil-${i}`, source.value));
    assert.equal(R.collisions(), m - 1);
    assert.equal(R.collisionRate(), (m - 1) / (honest.length + m));
    resolve(R);
    assert.equal(R.weightFor(prf(source.authorityKey, source.id)), source.value);
  }
});

test("R_svc: forged, unregistered, out-of-window, misdirected, and replayed attestations are rejected; overlapping windows are duplicates; omitting failures makes k/m one", () => {
  const keys = new Map(Array.from({ length: 10 }, (_, i) => [`c${i}`, `key-c${i}`] as [string, string]));
  const atts = Array.from({ length: 10 }, (_, i) => attest(`key-c${i}`, `c${i}`, "conn", 100 + i, i < 7 ? "honored" : "failed"));
  const st: ServiceStatement = { connector: "conn", t0: 100, t1: 199, m: 10, k: 7 };
  const swap = (a: Attestation): Attestation[] => [a, ...atts.slice(1)];
  assert.ok(verifySvcClaim(keys, st, atts));
  assert.equal(verifySvcClaim(keys, { ...st, k: 8 }, atts), false);                                     // more honored than attested
  assert.equal(verifySvcClaim(keys, { ...st, m: 11 }, atts), false);                                    // m is the witness size
  assert.equal(verifySvcClaim(keys, { ...st, k: -3 }, atts), false);
  assert.equal(verifySvcClaim(keys, st, swap(attest("wrong-key", "c0", "conn", 100, "honored"))), false);  // forged signature
  assert.equal(verifySvcClaim(keys, st, swap({ ...atts[7]!, signer: "c0", outcome: "honored" })), false);  // outcome edited after signing
  assert.equal(verifySvcClaim(keys, st, swap(attest("key-x", "x", "conn", 100, "honored"))), false);       // key not in the counterparty set
  assert.equal(verifySvcClaim(keys, st, swap(attest("key-c0", "c0", "conn", 99, "honored"))), false);      // outside [t0, t1]
  assert.equal(verifySvcClaim(keys, st, swap(attest("key-c0", "c0", "other", 100, "honored"))), false);    // attests another connector
  assert.equal(verifySvcClaim(keys, { ...st, k: 10 }, [...atts.slice(0, 7), atts[0]!, atts[0]!, atts[0]!]), false); // replay
  // Documented failure mode of the ratio, not a pass condition: the claimant picks the witness, so the three failures can be left out.
  assert.ok(verifySvcClaim(keys, { ...st, m: 7, k: 7 }, atts.slice(0, 7)));

  const R = new ZkRegistry({ kind: "trusted" }, keys);
  assert.equal(R.submitService({ ...st, k: 8 }, atts), "invalid");
  assert.equal(R.submitService(st, atts), "accepted");
  assert.equal(R.submitService(st, atts), "duplicate");                    // the same window twice
  const later = Array.from({ length: 3 }, (_, i) => attest(`key-c${i}`, `c${i}`, "conn", 150 + i, "honored"));
  assert.equal(R.submitService({ connector: "conn", t0: 150, t1: 250, m: 3, k: 3 }, later), "duplicate"); // overlaps [100, 199]
  const next = Array.from({ length: 3 }, (_, i) => attest(`key-c${i}`, `c${i}`, "conn", 200 + i, "honored"));
  assert.equal(R.submitService({ connector: "conn", t0: 200, t1: 299, m: 3, k: 3 }, next), "accepted");
  assert.deepEqual(R.service("conn").map((s) => s.k), [7, 3]);

  // Under the optimistic verifier a false receipt is slashed and frees its window; a true one is final after Δ.
  const O = new ZkRegistry(OPTIMISTIC, keys);
  assert.equal(O.submitService({ ...st, k: 8 }, atts), "pending");
  assert.equal(O.submitService(st, atts), "duplicate");
  assert.ok(O.disproveService("conn", 100));
  assert.equal(O.submitService(st, atts), "pending");
  assert.equal(O.disproveService("conn", 100), false);
  assert.equal(O.finalizeService("conn", 100), false);
  assert.equal(O.service("conn").length, 0);
  O.advance(P.delta);
  assert.ok(O.finalizeService("conn", 100));
  assert.deepEqual(O.service("conn").map((s) => s.k), [7]);
  assert.equal(O.costs().slashed, OPTIMISTIC.bond);

  // S4's release condition as a statement in R_svc: a bond asserted on a receipt below the bonded threshold is slashed.
  const bonded = (s: ServiceStatement, a: Attestation[]) => verifySvcClaim(keys, s, a) && s.k * 10 >= s.m * 9;
  const e = new Escrow(500_000, P);
  e.assert(0, bonded(st, atts));
  assert.ok(e.disprove(10));
  assert.equal(e.state, "slashed");
});

test("S5 at the registry: manufactured demand verifies in R_svc and earns no netted service weight; attested-but-unobserved service shows as service-versus-demand inconsistency at full and at 12% coverage", () => {
  const agents = Array.from({ length: 40 }, (_, i) => `n${i}`);
  const keys = new Map(agents.map((a) => [a, `key-${a}`] as [string, string]));
  const benign = benignTrace(agents, 4_000);
  const relay4 = coalitionTrace(agents, ["n0", "n1", "n2", "n3"], 4_000);
  const claimant = "n0";
  // Every payment to the claimant is attested as honored service by its payer.
  const receipt = (trace: Flow[]): [ServiceStatement, Attestation[]] => {
    const atts: Attestation[] = [];
    trace.forEach((f, t) => { if (f.payee === claimant) atts.push(attest(keys.get(f.payer)!, f.payer, claimant, t, "honored")); });
    return [{ connector: claimant, t0: 0, t1: 2 * trace.length, m: atts.length, k: atts.length }, atts];
  };
  const [stBenign, attsBenign] = receipt(benign);
  const [stRelay, attsRelay] = receipt(relay4);
  // The relation cannot tell them apart: the relay's attestations are genuine signatures by registered keys.
  assert.ok(verifySvcClaim(keys, stBenign, attsBenign));
  assert.ok(verifySvcClaim(keys, stRelay, attsRelay));
  assert.ok(stRelay.k > 5 * stBenign.k); // unnetted, the relay out-earns honest service
  assert.equal(nettedServiceWeight(stRelay, relay4), 0);
  assert.ok(nettedServiceWeight(stBenign, benign) >= 0.8 * stBenign.k);

  // Colluding counterparties sign for service that never moved value: nine attestations for each real one.
  const padded = [...attsBenign];
  for (let i = 0; padded.length < 10 * attsBenign.length; i++) padded.push(attest(keys.get(`n${1 + (i % 39)}`)!, `n${1 + (i % 39)}`, claimant, benign.length + i, "honored"));
  const stPadded: ServiceStatement = { ...stBenign, m: padded.length, k: padded.length };
  assert.ok(verifySvcClaim(keys, stPadded, padded));
  assert.equal(serviceDemandInconsistency(stBenign, benign), 0);
  assert.ok(Math.abs(serviceDemandInconsistency(stPadded, benign) - 0.9) < 1e-9);
  // At 12% coverage the estimate is noisy on a claimant this small, so the honest value is not zero; the
  // threshold has to scale with coverage × volume, as for cycle share.
  const thin = sample(benign, 0.12);
  assert.ok(serviceDemandInconsistency(stBenign, thin, 0.12) < 0.5, `honest at 12%: ${serviceDemandInconsistency(stBenign, thin, 0.12)}`);
  assert.ok(serviceDemandInconsistency(stPadded, thin, 0.12) > 0.8, `padded at 12%: ${serviceDemandInconsistency(stPadded, thin, 0.12)}`);
});
