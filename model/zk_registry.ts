// Proof-carrying registry as a settlement object. A claim is typed in the tuple of §2.1:
//   𝒜  knowledge of a witness for 𝓡_cap or 𝓡_svc        v  the claimed weight
//   F  the verifier's clock (§4.4): at once under a trusted verifier, Δ under the optimistic game of §5
//   X  none; a claim is not spendable                    Λ  re-claim at every root
//   Γ  the verifier, and whoever supplies its view of 𝒮_n   τ  the next root
// Witnesses Proposition S3, and the registry-side statistics of §6.4, on finite cases. It reuses the
// simulated 𝓡_cap verifier of registry.ts and the Escrow state machine of escrow.ts, and adds what the
// registry of registry.ts leaves to its caller: a root the registry itself holds, public checks on the
// statement, a clock, and expiry. The proof system is NOT implemented, and neither are signatures: an
// attestation is an HMAC under a key the simulated verifier also holds.

import { createHmac } from "node:crypto";
import { Escrow, type Costs, type EscrowParams } from "./escrow.ts";
import type { ObjectClass, SettlementLedger } from "./ledger.ts";
import { SettledSet, verifyCapClaim, type SettledObject, type Statement, type Witness } from "./registry.ts";
import { repeatedCycleShare, type Flow } from "./warden.ts";

export type Verifier =
  | { kind: "trusted" }                                          // the allocator or the Ark server checks the proof itself
  | { kind: "optimistic"; bond: number; params: EscrowParams };  // the claimant asserts; any challenger may disprove within Δ

export type ClaimState = "pending" | "final" | "slashed";
export type Outcome = "accepted" | "pending" | "invalid" | "duplicate";

/** What the registry records, and all that an observer of the registry sees: (cm, v, nf) and the clock state. Never ρ. */
export interface ClaimRecord { epoch: number; cm: string; v: number; nf: string; state: ClaimState; }

export type AttestedOutcome = "honored" | "failed";
export interface Attestation { signer: string; connector: string; t: number; outcome: AttestedOutcome; sig: string; }
export interface ServiceStatement { connector: string; t0: number; t1: number; m: number; k: number; }
export interface ServiceRecord extends ServiceStatement { state: ClaimState; }

const sign = (key: string, signer: string, connector: string, t: number, outcome: AttestedOutcome): string =>
  createHmac("sha256", key).update(JSON.stringify([signer, connector, t, outcome])).digest("hex");

/** Simulated a_j = Sig_j(κ, t_j, outcome_j). */
export const attest = (key: string, signer: string, connector: string, t: number, outcome: AttestedOutcome): Attestation =>
  ({ signer, connector, t, outcome, sig: sign(key, signer, connector, t, outcome) });

/** Simulated verifier for R_svc: m distinct attestations under registered keys, inside the window, at least k honored. */
export function verifySvcClaim(counterparties: ReadonlyMap<string, string>, st: ServiceStatement, atts: readonly Attestation[]): boolean {
  if (![st.t0, st.t1, st.m, st.k].every(Number.isSafeInteger)) return false;
  if (st.t0 > st.t1 || st.m < 1 || st.k < 0 || st.k > st.m || atts.length !== st.m) return false;
  const seen = new Set<string>();
  let honored = 0;
  for (const a of atts) {
    const key = counterparties.get(a.signer);
    if (key === undefined || a.connector !== st.connector || a.t < st.t0 || a.t > st.t1) return false;
    if (a.sig !== sign(key, a.signer, a.connector, a.t, a.outcome)) return false;
    if (seen.has(a.sig)) return false;                    // {a_j} is a set: a replayed attestation counts once
    seen.add(a.sig);
    if (a.outcome === "honored") honored += 1;
  }
  return honored >= st.k;
}

/**
 * 𝒮_n as a verifier reads it off the extended ledger: one object per (class, holder), valued at settled
 * holdings minus holds, so value inside a pending event is claimable by no one until its clock fires (S1).
 * Class C is left out: channel balances are not a public settled set (§4.4).
 */
export function settledView(L: SettlementLedger, accounts: Array<{ cls: ObjectClass; holder: string; authorityKey: string }>): SettledObject[] {
  const out: SettledObject[] = [];
  for (const a of accounts) {
    if (a.cls === "C") continue;
    const value = L.available(a.cls, a.holder);
    if (value > 0) out.push({ id: `${a.cls}:${a.holder}`, value, authorityKey: a.authorityKey });
  }
  return out;
}

interface Entry<R extends { state: ClaimState }> { rec: R; game?: Escrow; }

interface Epoch {
  set: SettledSet;
  root: string;
  live: Map<string, Entry<ClaimRecord>>;  // nullifier set: pending and final claims
  claims: Array<Entry<ClaimRecord>>;
  collisions: number;
}

export class ZkRegistry {
  readonly verifier: Verifier;
  private readonly counterparties: ReadonlyMap<string, string>;
  private readonly epochs: Epoch[] = [];
  private readonly receipts: Array<Entry<ServiceRecord>> = [];
  private readonly games: Escrow[] = [];
  height = 0;

  constructor(verifier: Verifier = { kind: "trusted" }, counterparties: ReadonlyMap<string, string> = new Map()) {
    if (verifier.kind === "optimistic") {
      if (!Number.isSafeInteger(verifier.bond) || verifier.bond <= 0) throw new Error("bond must be a positive integer");
      if (!Number.isInteger(verifier.params.delta) || verifier.params.delta <= 0) throw new Error("delta must be a positive integer");
    }
    this.verifier = verifier;
    this.counterparties = new Map(counterparties);
  }

  /** Current epoch n, or −1 before the first root. */
  get epoch(): number { return this.epochs.length - 1; }

  root(epoch = this.epoch): string | undefined { return this.epochs[epoch]?.root; }

  advance(blocks: number): void {
    if (!Number.isInteger(blocks) || blocks < 0) throw new Error("blocks must be a nonnegative integer");
    this.height += blocks;
  }

  /**
   * The verifier publishes root_n over its own copy of 𝒮_n. Claims are admitted against the current root
   * only; claims of earlier epochs keep their epoch, still resolve, and carry no weight in this one.
   */
  rotate(objects: Iterable<SettledObject>): string {
    const set = new SettledSet();
    for (const o of objects) {
      if (!Number.isSafeInteger(o.value) || o.value <= 0) throw new Error("object value must be a positive integer");
      if (set.has(o.id)) throw new Error(`duplicate object id ${o.id}`);
      set.add({ ...o });
    }
    const root = set.root();
    this.epochs.push({ set, root, live: new Map(), claims: [], collisions: 0 });
    return root;
  }

  /** The verifier's clock: a trusted verifier decides at once; the optimistic one asserts and waits Δ. */
  private admit<R extends { state: ClaimState }>(rec: Omit<R, "state">, holds: boolean): Entry<R> {
    if (this.verifier.kind === "trusted") return { rec: { ...rec, state: "final" } as R };
    const game = new Escrow(this.verifier.bond, this.verifier.params, this.height);
    game.assert(this.height, holds);
    this.games.push(game);
    return { rec: { ...rec, state: "pending" } as R, game };
  }

  private step(e: Entry<{ state: ClaimState }> | undefined, move: "disprove" | "withdraw"): boolean {
    if (!e?.game || e.rec.state !== "pending") return false;
    if (!e.game[move](this.height)) return false;
    e.rec.state = move === "disprove" ? "slashed" : "final";
    return true;
  }

  /** Submit a claim on R_cap. The witness reaches only the (simulated) verifier; the record keeps (cm, v, nf). */
  submit(st: Statement, w: Witness): Outcome {
    const ep = this.epochs[this.epoch];
    // v and root are public. A negative, fractional, or NaN v would pass the value bound of R_cap and corrupt allocate.
    if (!ep || !Number.isSafeInteger(st.v) || st.v <= 0 || st.root !== ep.root) return "invalid";
    const holds = verifyCapClaim(ep.set, st, w);
    if (this.verifier.kind === "trusted" && !holds) return "invalid";
    if (ep.live.has(st.nf)) { ep.collisions += 1; return "duplicate"; }
    // All checks precede any mutation.
    const c = this.admit<ClaimRecord>({ epoch: this.epoch, cm: st.cm, v: st.v, nf: st.nf }, holds);
    ep.live.set(st.nf, c);
    ep.claims.push(c);
    return c.rec.state === "final" ? "accepted" : "pending";
  }

  /** Any challenger, within Δ; succeeds iff the claim is false. A slashed claim releases its nullifier, as an aborted event releases its hold. */
  disprove(nf: string, epoch = this.epoch): boolean {
    const ep = this.epochs[epoch];
    if (!ep || !this.step(ep.live.get(nf), "disprove")) return false;
    ep.live.delete(nf);
    return true;
  }

  /** After Δ with no disprove, the claim is final and carries weight. */
  finalize(nf: string, epoch = this.epoch): boolean {
    return this.step(this.epochs[epoch]?.live.get(nf), "withdraw");
  }

  private finals(epoch: number): ClaimRecord[] {
    return (this.epochs[epoch]?.claims ?? []).map((c) => c.rec).filter((r) => r.state === "final");
  }

  records(epoch = this.epoch): ClaimRecord[] {
    return (this.epochs[epoch]?.claims ?? []).map((c) => ({ ...c.rec }));
  }

  pending(epoch = this.epoch): number {
    return (this.epochs[epoch]?.claims ?? []).filter((c) => c.rec.state === "pending").length;
  }

  /** Weight the registry attributes to a nullifier in an epoch: final claims only. */
  weightFor(nf: string, epoch = this.epoch): number {
    return this.finals(epoch).filter((r) => r.nf === nf).reduce((a, r) => a + r.v, 0);
  }

  totalWeight(epoch = this.epoch): number {
    return this.finals(epoch).reduce((a, r) => a + r.v, 0);
  }

  /** §6.4: nullifier collisions over admitted-or-colliding claims. Exactly zero under honest claims. */
  collisionRate(epoch = this.epoch): number {
    const ep = this.epochs[epoch];
    if (!ep || ep.collisions === 0) return 0;
    return ep.collisions / (ep.collisions + ep.claims.length);
  }

  collisions(epoch = this.epoch): number { return this.epochs[epoch]?.collisions ?? 0; }

  /** Fixed-pool integer allocation over an epoch's final claims, remainder to no one. Refused while any claim's clock is running. */
  allocate(pool: number, epoch = this.epoch): Map<string, number> {
    if (!Number.isSafeInteger(pool) || pool < 0) throw new Error("pool must be a nonnegative integer");
    if (this.pending(epoch) > 0) throw new Error("claims pending");
    const total = BigInt(this.totalWeight(epoch));
    const out = new Map<string, number>();
    for (const r of this.finals(epoch)) out.set(r.cm, (out.get(r.cm) ?? 0) + Number((BigInt(pool) * BigInt(r.v)) / total));
    return out;
  }

  /**
   * Submit a service receipt on R_svc. The statement names κ and the window, so claim-once needs no
   * nullifier: a window overlapping a live receipt of the same connector is a duplicate.
   */
  submitService(st: ServiceStatement, atts: readonly Attestation[]): Outcome {
    const holds = verifySvcClaim(this.counterparties, st, atts);
    if (this.verifier.kind === "trusted" && !holds) return "invalid";
    const overlaps = (r: ServiceRecord) => r.connector === st.connector && r.state !== "slashed" && st.t0 <= r.t1 && r.t0 <= st.t1;
    if (this.receipts.some((e) => overlaps(e.rec))) return "duplicate";
    const e = this.admit<ServiceRecord>({ ...st }, holds);
    this.receipts.push(e);
    return e.rec.state === "final" ? "accepted" : "pending";
  }

  private receipt(connector: string, t0: number): Entry<ServiceRecord> | undefined {
    return this.receipts.find((e) => e.rec.connector === connector && e.rec.t0 === t0 && e.rec.state === "pending");
  }

  disproveService(connector: string, t0: number): boolean { return this.step(this.receipt(connector, t0), "disprove"); }

  finalizeService(connector: string, t0: number): boolean { return this.step(this.receipt(connector, t0), "withdraw"); }

  /** Final service receipts of a connector. */
  service(connector: string): ServiceRecord[] {
    return this.receipts.map((e) => e.rec).filter((r) => r.connector === connector && r.state === "final").map((r) => ({ ...r }));
  }

  /** Fees and capital-time across every optimistic game, and bond value slashed. All zero under a trusted verifier. */
  costs(): Costs & { slashed: number } {
    const out = { operatorFees: 0, challengerFees: 0, capitalBlocks: 0, slashed: 0 };
    for (const g of this.games) {
      out.operatorFees += g.costs.operatorFees;
      out.challengerFees += g.costs.challengerFees;
      out.capitalBlocks += g.costs.capitalBlocks;
      if (g.state === "slashed") out.slashed += g.bond;
    }
    return out;
  }
}

/**
 * S5 service weight: the honored count k, netted by the share of the connector's volume that lies on
 * heavy short cycles through it (§6.3). k and not k/m: the claimant chooses the witness, so it can leave
 * failed attestations out and make the ratio one at will.
 */
export function nettedServiceWeight(st: ServiceStatement, trace: Flow[], maxLen = 4, minMultiplicity = 10): number {
  return Math.floor(st.k * (1 - repeatedCycleShare(trace, st.connector, maxLen, minMultiplicity)));
}

/**
 * §6.4 service-versus-demand inconsistency: the share of claimed honored service that the warden's
 * demand estimate does not support. The estimate is payments to the connector in the warden's trace,
 * scaled by its observation coverage.
 */
export function serviceDemandInconsistency(st: ServiceStatement, trace: Flow[], coverage = 1): number {
  if (st.k <= 0) return 0;
  let seen = 0;
  for (const f of trace) if (f.payee === st.connector) seen += 1;
  return Math.max(0, st.k - seen / coverage) / st.k;
}
