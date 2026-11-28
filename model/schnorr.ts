// BIP340 Schnorr signatures, Schnorr adaptor signatures, and a DLC-style outcome oracle, on the
// secp256k1 arithmetic of ark_cash.ts.
//
//   - schnorrSign / schnorrVerify follow BIP340 exactly and are checked against its published vectors.
//   - An adaptor pre-signature (R, s', T) is a BIP340 signature short of one secret: whoever learns
//     t with t·G = T completes it as (R.x, s' + t), and whoever sees both learns t. Pre-signatures are
//     made with R = k·G + T of even y, so the completed signature is an ordinary BIP340 signature.
//   - The oracle announces a nonce R for an event, then signs exactly one outcome message with it.
//     Anyone can compute the attestation point S_o = R + e_o·X for every outcome in advance, which is
//     what lets a party pre-sign "valid iff the oracle attests o". Signing two outcomes with one nonce
//     reveals the oracle's key.
//
// Nonces for the adaptor and the oracle are derived here from the secret and the message, which is
// enough for a model and is not a recommendation.

import { createHash, randomBytes } from "node:crypto";
import { G, N, mul, add, sub, eq, ser, type Point } from "./ark_cash.ts";

const FP = (1n << 256n) - (1n << 32n) - 977n;

function powmod(b: bigint, e: bigint, m: bigint): bigint {
  let r = 1n; b %= m; if (b < 0n) b += m;
  while (e > 0n) { if (e & 1n) r = (r * b) % m; b = (b * b) % m; e >>= 1n; }
  return r;
}
const modn = (a: bigint): bigint => { const r = a % N; return r < 0n ? r + N : r; };

export const sha256 = (...parts: Array<Uint8Array | string>): Buffer => {
  const h = createHash("sha256");
  for (const p of parts) h.update(p);
  return h.digest();
};
export const taggedHash = (tag: string, ...parts: Uint8Array[]): Buffer => {
  const t = sha256(tag);
  return sha256(t, t, ...parts);
};
export const be32 = (n: bigint): Buffer => Buffer.from(n.toString(16).padStart(64, "0"), "hex");
export const int = (b: Uint8Array): bigint => (b.length === 0 ? 0n : BigInt("0x" + Buffer.from(b).toString("hex")));
export const hex = (b: Uint8Array): string => Buffer.from(b).toString("hex");
export const unhex = (s: string): Buffer => Buffer.from(s, "hex");

/** a·A + b·B with zero terms dropped; throws at the point at infinity, as ark_cash.ts does. */
function lin(a: bigint, A: Point, b: bigint, B: Point): Point {
  a = modn(a); b = modn(b);
  if (a === 0n) return mul(b, B);
  if (b === 0n) return mul(a, A);
  return add(mul(a, A), mul(b, B));
}

/** BIP340 lift_x: the point with this x and even y. */
export function liftX(x: bigint): Point {
  if (x >= FP) throw new Error("x is not a field element");
  const c = (x * x * x + 7n) % FP;
  const y = powmod(c, (FP + 1n) / 4n, FP);
  if ((y * y) % FP !== c) throw new Error("x is not on the curve");
  return { x, y: y & 1n ? FP - y : y };
}

/** A key normalized to an even-y point, as BIP340 signing normalizes internally. `x` is the x-only key, hex. */
export interface Key { readonly d: bigint; readonly P: Point; readonly x: string }

export function keyFrom(d0: bigint): Key {
  if (d0 <= 0n || d0 >= N) throw new Error("secret key out of range");
  const P0 = mul(d0, G);
  const odd = (P0.y & 1n) === 1n;
  return { d: odd ? N - d0 : d0, P: odd ? { x: P0.x, y: FP - P0.y } : P0, x: hex(be32(P0.x)) };
}

export function randomKey(): Key {
  for (;;) { const d = int(randomBytes(32)) % N; if (d !== 0n) return keyFrom(d); }
}

/** Deterministic key for fixtures. */
export const keyFromSeed = (seed: string): Key => keyFrom(modn(int(sha256("p2p-fixture-key|", seed))) || 1n);

const challenge = (rx: Uint8Array, px: Uint8Array, m: Uint8Array): bigint =>
  modn(int(taggedHash("BIP0340/challenge", rx, px, m)));

const ZERO32 = Buffer.alloc(32);

/** BIP340 Sign(sk, m, aux_rand). */
export function schnorrSign(m: Uint8Array, d0: bigint, aux: Uint8Array = ZERO32): Buffer {
  const key = keyFrom(d0);
  const px = be32(key.P.x);
  const masked = be32(key.d ^ int(taggedHash("BIP0340/aux", aux)));
  const k0 = modn(int(taggedHash("BIP0340/nonce", masked, px, m)));
  if (k0 === 0n) throw new Error("nonce is zero");
  const R = mul(k0, G);
  const k = R.y & 1n ? N - k0 : k0;
  const rx = be32(R.x);
  return Buffer.concat([rx, be32(modn(k + challenge(rx, px, m) * key.d))]);
}

/** BIP340 Verify(pk, m, sig). Never throws. */
export function schnorrVerify(m: Uint8Array, pubx: Uint8Array, sig: Uint8Array): boolean {
  if (pubx.length !== 32 || sig.length !== 64) return false;
  try {
    const P = liftX(int(pubx));
    const r = int(sig.subarray(0, 32));
    const s = int(sig.subarray(32, 64));
    if (r >= FP || s >= N) return false;
    const e = challenge(sig.subarray(0, 32), pubx, m);
    const R = lin(s, G, N - e, P);
    return (R.y & 1n) === 0n && R.x === r;
  } catch {
    return false; // infinity, or a key that does not lift
  }
}

// ───────────────────────────── adaptor signatures ─────────────────────────────

/** A pre-signature: completes to a BIP340 signature under the signer's key once t with t·G = T is known. */
export interface PreSig { readonly R: Point; readonly s: bigint; readonly T: Point }

export function adaptorSign(m: Uint8Array, d0: bigint, T: Point, aux: Uint8Array = ZERO32): PreSig {
  const key = keyFrom(d0);
  const px = be32(key.P.x);
  for (let c = 0n; ; c++) {
    const k = modn(int(taggedHash("p2p/adaptor-nonce", be32(key.d), unhex(ser(T)), m, aux, be32(c))));
    if (k === 0n) continue;
    let R: Point;
    try { R = add(mul(k, G), T); } catch { continue; }
    if (R.y & 1n) continue; // BIP340 needs an even-y nonce point; T's secret is unknown, so retry
    return { R, s: modn(k + challenge(be32(R.x), px, m) * key.d), T };
  }
}

/** s'·G + T = R + e·P, with R of even y. Never throws. */
export function adaptorVerify(m: Uint8Array, pubx: Uint8Array, pre: PreSig): boolean {
  if (pre.R.y & 1n) return false;
  try {
    const P = liftX(int(pubx));
    const e = challenge(be32(pre.R.x), pubx, m);
    return eq(add(mul(pre.s, G), pre.T), add(pre.R, mul(e, P)));
  } catch {
    return false;
  }
}

/** Complete a pre-signature with the adaptor secret. */
export const adapt = (pre: PreSig, t: bigint): Buffer => Buffer.concat([be32(pre.R.x), be32(modn(pre.s + t))]);

/** Recover the adaptor secret from a pre-signature and its completion. */
export const extractSecret = (pre: PreSig, sig: Uint8Array): bigint => modn(int(sig.subarray(32, 64)) - pre.s);

// ───────────────────────────── outcome oracle ─────────────────────────────

export interface Announcement { readonly oracle: string; readonly event: string; readonly outcomes: readonly string[]; readonly R: Point }
export interface Attestation { readonly event: string; readonly outcome: string; readonly s: bigint }

export const outcomeMessage = (event: string, outcome: string): Buffer => sha256(`p2p-oracle-v1|${event}|${outcome}`);

const outcomeChallenge = (a: Announcement, outcome: string): bigint =>
  challenge(be32(a.R.x), unhex(a.oracle), outcomeMessage(a.event, outcome));

/** S_o = R + e_o·X: the point whose secret the oracle reveals iff it attests outcome o. */
export function attestationPoint(a: Announcement, outcome: string): Point {
  if (!a.outcomes.includes(outcome)) throw new Error(`outcome ${outcome} not announced for ${a.event}`);
  return add(a.R, mul(outcomeChallenge(a, outcome), liftX(int(unhex(a.oracle)))));
}

/** An attestation is a BIP340 signature (R.x, s) on the outcome message under the oracle key. */
export const verifyAttestation = (a: Announcement, att: Attestation): boolean =>
  att.event === a.event && a.outcomes.includes(att.outcome) &&
  schnorrVerify(outcomeMessage(a.event, att.outcome), unhex(a.oracle), Buffer.concat([be32(a.R.x), be32(att.s)]));

export class Oracle {
  readonly key: Key;
  private readonly nonces = new Map<string, bigint>();
  private readonly attested = new Map<string, string>();

  constructor(key: Key = randomKey()) { this.key = key; }

  announce(event: string, outcomes: readonly string[]): Announcement {
    if (this.nonces.has(event)) throw new Error(`event ${event} already announced`);
    const k0 = modn(int(taggedHash("p2p/oracle-nonce", be32(this.key.d), sha256(event))));
    const R0 = mul(k0, G);
    const odd = (R0.y & 1n) === 1n;
    this.nonces.set(event, odd ? N - k0 : k0);
    return { oracle: this.key.x, event, outcomes: [...outcomes], R: odd ? { x: R0.x, y: FP - R0.y } : R0 };
  }

  /** Sign an outcome with the event's nonce. An honest oracle calls this once per event; see attest. */
  signOutcome(a: Announcement, outcome: string): Attestation {
    const k = this.nonces.get(a.event);
    if (k === undefined) throw new Error(`event ${a.event} not announced`);
    if (!a.outcomes.includes(outcome)) throw new Error(`outcome ${outcome} not announced`);
    return { event: a.event, outcome, s: modn(k + outcomeChallenge(a, outcome) * this.key.d) };
  }

  attest(a: Announcement, outcome: string): Attestation {
    const prior = this.attested.get(a.event);
    if (prior !== undefined && prior !== outcome) throw new Error(`event ${a.event} already attested ${prior}`);
    this.attested.set(a.event, outcome);
    return this.signOutcome(a, outcome);
  }

  attestedOutcome(event: string): string | undefined { return this.attested.get(event); }
}

/** Two attestations of different outcomes under one nonce give up the oracle's key: x = (s1 − s2)/(e1 − e2). */
export function extractOracleKey(a: Announcement, x: Attestation, y: Attestation): bigint {
  const de = modn(outcomeChallenge(a, x.outcome) - outcomeChallenge(a, y.outcome));
  if (de === 0n) throw new Error("same outcome");
  return modn((x.s - y.s) * powmod(de, N - 2n, N));
}

export { sub, eq, mul, add, G, N, type Point };
