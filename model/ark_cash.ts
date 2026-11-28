// Chaumian coupons over Ark leaves. The coupon is the float; the leaf is the vault.
//
// The cash problem: a bearer instrument that transfers instantly and offline, for amounts too small to
// settle on-chain, with the issuer's exposure bounded and public. Chaumian ecash has the instrument and
// an unbounded, unauditable issuer. Ark has unilateral exit and no bearer instrument: an out-of-round
// transfer needs the server online and inherits the sender's exit path. This model puts the two
// together without privacy as a goal, so every number the referee needs is public.
//
//   - A round's VTXO tree has user leaves (ordinary Ark VTXOs with owner_csv_exit) and one reserve
//     leaf owned by the server as mint. Its value A_n is on-chain-committed through the round root.
//   - Coupons are blind signatures under a per-round, per-denomination keyset. They are issued only
//     by forfeiting a user leaf into the reserve, or by the operator selling claims it has already
//     backed from its own capital. Lightning never changes supply: that is the rule that closes the
//     unaccountable float of every mint proof-of-liabilities scheme.
//   - A coupon is redeemed by swap (new coupons), by conversion into a user leaf in the current
//     round (which is the holder's route back to unilateral exit), or by a Lightning payment the
//     operator fronts and recovers from the reserve.
//   - At round close the mint publishes its books: issued, burned, outstanding, reserve. The next
//     round's reserve VTXO carries those books and the new keyset in its tapscript tree, so the
//     comparator outstanding ≤ reserve runs on two public numbers bound to the round transaction.
//     That comparator is UTXO-Ref's solvency referee (cap ≤ reserve) with its inputs renamed, and the
//     optimistic game around it is escrow.ts.
//   - Keysets live two rounds. A coupon not redeemed by then is dead; its remainder is reported as
//     expired, not hidden. The float a holder can lose to a vanished server is therefore bounded by
//     what they hold across two rounds, and user leaves are untouched.
//
// What is real here: secp256k1 arithmetic, the BDHKE blind signature and the NUT-12 DLEQ proof, the
// offline receiver check, the nullifier set, the books, the Taproot leaf set and path witness in
// UTXO-Ref's manifest shape, and the Cairo-side binding commitment computed exactly as
// ark_zk_miniscript_proof.js computes it. What is not: no transaction is built, the "round root" is a
// Merkle root standing in for the round transaction's output commitment, the proof system is not run,
// and the hidden-issuance fraud proof is verifiable by any watcher but not by Bitcoin Script.

import { createHash, randomBytes } from "node:crypto";
import { Escrow, type EscrowParams } from "./escrow.ts";

// ───────────────────────────── secp256k1 (affine API, Jacobian arithmetic) ─────────────────────────────

const P = (1n << 256n) - (1n << 32n) - 977n;
export const N = 0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141n;
const GX = 0x79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798n;
const GY = 0x483ada7726a3c4655da4fbfc0e1108a8fd17b448a68554199c47d08ffb10d4b8n;

export interface Point { readonly x: bigint; readonly y: bigint }
interface Jac { X: bigint; Y: bigint; Z: bigint }
const INF: Jac = { X: 0n, Y: 1n, Z: 0n };

const mod = (a: bigint, m: bigint = P): bigint => { const r = a % m; return r < 0n ? r + m : r; };

function inv(a: bigint, m: bigint = P): bigint {
  let r0 = mod(a, m), r1 = m, s0 = 1n, s1 = 0n;
  while (r1 !== 0n) {
    const q = r0 / r1;
    [r0, r1] = [r1, r0 - q * r1];
    [s0, s1] = [s1, s0 - q * s1];
  }
  if (r0 !== 1n) throw new Error("not invertible");
  return mod(s0, m);
}

function modpow(b: bigint, e: bigint, m: bigint = P): bigint {
  let r = 1n; b = mod(b, m);
  while (e > 0n) { if (e & 1n) r = (r * b) % m; b = (b * b) % m; e >>= 1n; }
  return r;
}

const toJac = (p: Point): Jac => ({ X: p.x, Y: p.y, Z: 1n });

function toAffine(j: Jac): Point {
  if (j.Z === 0n) throw new Error("point at infinity");
  const zi = inv(j.Z), zi2 = mod(zi * zi);
  return { x: mod(j.X * zi2), y: mod(j.Y * zi2 * zi) };
}

function jdouble(p: Jac): Jac {
  if (p.Z === 0n || p.Y === 0n) return INF;
  const Y2 = mod(p.Y * p.Y);
  const S = mod(4n * p.X * Y2);
  const M = mod(3n * p.X * p.X);
  const X3 = mod(M * M - 2n * S);
  return { X: X3, Y: mod(M * (S - X3) - 8n * Y2 * Y2), Z: mod(2n * p.Y * p.Z) };
}

function jadd(p: Jac, q: Jac): Jac {
  if (p.Z === 0n) return q;
  if (q.Z === 0n) return p;
  const Z1Z1 = mod(p.Z * p.Z), Z2Z2 = mod(q.Z * q.Z);
  const U1 = mod(p.X * Z2Z2), U2 = mod(q.X * Z1Z1);
  const S1 = mod(p.Y * Z2Z2 * q.Z), S2 = mod(q.Y * Z1Z1 * p.Z);
  if (U1 === U2) return S1 === S2 ? jdouble(p) : INF;
  const H = mod(U2 - U1), R = mod(S2 - S1);
  const HH = mod(H * H), HHH = mod(HH * H), V = mod(U1 * HH);
  const X3 = mod(R * R - HHH - 2n * V);
  return { X: X3, Y: mod(R * (V - X3) - S1 * HHH), Z: mod(H * p.Z * q.Z) };
}

function jmul(k: bigint, p: Jac): Jac {
  let r = INF, a = p, e = mod(k, N);
  while (e > 0n) { if (e & 1n) r = jadd(r, a); a = jdouble(a); e >>= 1n; }
  return r;
}

export const G: Point = { x: GX, y: GY };
export const mul = (k: bigint, p: Point): Point => toAffine(jmul(k, toJac(p)));
export const add = (a: Point, b: Point): Point => toAffine(jadd(toJac(a), toJac(b)));
export const neg = (a: Point): Point => ({ x: a.x, y: mod(-a.y) });
export const sub = (a: Point, b: Point): Point => add(a, neg(b));
export const eq = (a: Point, b: Point): boolean => a.x === b.x && a.y === b.y;
/** Compressed SEC1 encoding, hex. */
export const ser = (p: Point): string => (p.y & 1n ? "03" : "02") + p.x.toString(16).padStart(64, "0");

const sha256 = (...parts: Array<Buffer | string>): Buffer => {
  const h = createHash("sha256");
  for (const part of parts) h.update(part);
  return h.digest();
};
const hexOf = (b: Buffer): string => b.toString("hex");
const bigOf = (b: Buffer): bigint => BigInt("0x" + b.toString("hex"));

export function randomScalar(): bigint {
  for (;;) { const k = bigOf(randomBytes(32)) % N; if (k !== 0n) return k; }
}

/** NUT-00 hash-to-curve: x = sha256(sha256(DOMAIN ‖ msg) ‖ counter) until it lifts; even y. */
const DOMAIN = Buffer.from("Secp256k1_HashToCurve_Cashu_", "utf8");
export function hashToCurve(secret: string): Point {
  const msgHash = sha256(DOMAIN, Buffer.from(secret, "utf8"));
  for (let counter = 0; counter < 65536; counter++) {
    const c = Buffer.alloc(4); c.writeUInt32LE(counter);
    const x = bigOf(sha256(msgHash, c));
    if (x >= P) continue;
    const rhs = mod(x * x * x + 7n);
    const y = modpow(rhs, (P + 1n) / 4n);
    if (mod(y * y) !== rhs) continue;
    return { x, y: y & 1n ? mod(-y) : y };
  }
  throw new Error("hash_to_curve: no point found");
}

// ───────────────────────────── BDHKE with DLEQ (NUT-00 / NUT-12 shape) ─────────────────────────────

/** Powers of two, as Cashu does; one signing key per denomination, so the key authenticates the amount. */
export const DENOMINATIONS: readonly number[] = Array.from({ length: 21 }, (_, i) => 2 ** i);

export interface Keyset { round: number; id: string; keys: Map<number, { k: bigint; K: Point }> }

export function newKeyset(round: number): Keyset {
  const keys = new Map<number, { k: bigint; K: Point }>();
  for (const d of DENOMINATIONS) { const k = randomScalar(); keys.set(d, { k, K: mul(k, G) }); }
  // Keyset id: hash of the public keys in denomination order, as a wallet would pin it at round start.
  const id = hexOf(sha256(...DENOMINATIONS.map((d) => Buffer.from(ser(keys.get(d)!.K), "hex"))));
  return { round, id, keys };
}

/** Public half of a keyset: what an offline receiver carries. */
export type PublicKeyset = { round: number; id: string; K: Map<number, Point> };
export const publicKeyset = (ks: Keyset): PublicKeyset =>
  ({ round: ks.round, id: ks.id, K: new Map([...ks.keys].map(([d, v]) => [d, v.K])) });

export function splitAmount(v: number): number[] {
  if (!Number.isInteger(v) || v <= 0) throw new Error("amount must be a positive integer");
  const out: number[] = [];
  for (let i = DENOMINATIONS.length - 1; i >= 0; i--) { const d = DENOMINATIONS[i]; while (v >= d) { out.push(d); v -= d; } }
  return out;
}

export interface Blinded { B_: Point; amount: number }
export interface BlindSig { C_: Point; e: bigint; s: bigint; amount: number }
/** The bearer instrument. Everything a receiver needs to verify offline and a mint needs to redeem. */
export interface Coupon { round: number; amount: number; secret: string; C: Point; r: bigint; e: bigint; s: bigint }

const challenge = (R1: Point, R2: Point, K: Point, C_: Point): bigint =>
  bigOf(sha256(Buffer.from(ser(R1) + ser(R2) + ser(K) + ser(C_), "hex"))) % N;

/** Wallet: Y = H(x), B_ = Y + rG. */
export function blind(secret: string): { B_: Point; r: bigint } {
  const r = randomScalar();
  return { B_: add(hashToCurve(secret), mul(r, G)), r };
}

/** Mint: C_ = k·B_ under the denomination key, with a DLEQ proof that log_G K = log_{B_} C_. */
export function blindSign(ks: Keyset, b: Blinded): BlindSig {
  const key = ks.keys.get(b.amount);
  if (!key) throw new Error(`no key for denomination ${b.amount}`);
  const C_ = mul(key.k, b.B_);
  const rho = randomScalar();
  const e = challenge(mul(rho, G), mul(rho, b.B_), key.K, C_);
  return { C_, e, s: mod(rho + e * key.k, N), amount: b.amount };
}

export function verifyDleq(K: Point, B_: Point, C_: Point, e: bigint, s: bigint): boolean {
  try {
    const R1 = sub(mul(s, G), mul(e, K));
    const R2 = sub(mul(s, B_), mul(e, C_));
    return challenge(R1, R2, K, C_) === e;
  } catch { return false; }
}

/** Wallet: C = C_ − rK. */
export const unblind = (C_: Point, r: bigint, K: Point): Point => sub(C_, mul(r, K));

/** Receiver, offline: rebuild (B_, C_) from the coupon and check the DLEQ under the round's denomination key. */
export function verifyCouponOffline(c: Coupon, pk: PublicKeyset): boolean {
  if (c.round !== pk.round) return false;
  const K = pk.K.get(c.amount);
  if (!K) return false;
  try {
    const B_ = add(hashToCurve(c.secret), mul(c.r, G));
    const C_ = add(c.C, mul(c.r, K));
    return verifyDleq(K, B_, C_, c.e, c.s);
  } catch { return false; }
}

/** Mint-side check at redemption: k·H(x) = C. */
export function mintVerify(ks: Keyset, c: Coupon): boolean {
  const key = ks.keys.get(c.amount);
  return !!key && eq(mul(key.k, hashToCurve(c.secret)), c.C);
}

export interface Pending { secret: string; r: bigint; amount: number }

/** Wallet: blinded messages for a value, split into denominations, with the secrets kept aside. */
export function prepare(value: number): { blinded: Blinded[]; pending: Pending[] } {
  const blinded: Blinded[] = [], pending: Pending[] = [];
  for (const amount of splitAmount(value)) {
    const secret = hexOf(randomBytes(32));
    const { B_, r } = blind(secret);
    blinded.push({ B_, amount });
    pending.push({ secret, r, amount });
  }
  return { blinded, pending };
}

/** Wallet: check the issuer's DLEQ on the blinded pair, unblind, and assemble coupons. */
export function finish(pending: Pending[], sigs: BlindSig[], pk: PublicKeyset): Coupon[] {
  if (pending.length !== sigs.length) throw new Error("signature count mismatch");
  return pending.map((p, i) => {
    const sig = sigs[i];
    const K = pk.K.get(p.amount);
    if (!K || sig.amount !== p.amount) throw new Error("denomination mismatch");
    const B_ = add(hashToCurve(p.secret), mul(p.r, G));
    if (!verifyDleq(K, B_, sig.C_, sig.e, sig.s)) throw new Error("issuer DLEQ failed");
    return { round: pk.round, amount: p.amount, secret: p.secret, C: unblind(sig.C_, p.r, K), r: p.r, e: sig.e, s: sig.s };
  });
}

export const couponValue = (cs: readonly Coupon[]): number => cs.reduce((s, c) => s + c.amount, 0);

// ───────────────────────────── Taproot leaf set and claims, in UTXO-Ref's manifest shape ─────────────────────────────

export type Role =
  | "cooperative_round" | "owner_csv_exit" | "asp_forfeit_guard" | "utxoref_challenge_publication"
  | "ecash_reserve_leaf" | "ecash_coupon_issuance" | "ecash_coupon_redemption";

/** 1–3 and 5 are UTXO-Ref's codes (4 is dlc_virtual_cet_settlement, unused here); 6–8 are new. */
export const ROLE_CODES: Record<Role, number> = {
  cooperative_round: 1, owner_csv_exit: 2, asp_forfeit_guard: 3, utxoref_challenge_publication: 5,
  ecash_reserve_leaf: 6, ecash_coupon_issuance: 7, ecash_coupon_redemption: 8,
};

export const MAX_TAPROOT_PATH_DEPTH = 3; // the Cairo path witness is fixed-depth

function canonical(value: unknown): string {
  if (typeof value === "bigint") return JSON.stringify(value.toString());
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(canonical).join(",")}]`;
  const o = value as Record<string, unknown>;
  return `{${Object.keys(o).sort().map((k) => `${JSON.stringify(k)}:${canonical(o[k])}`).join(",")}}`;
}
export const hashCanonical = (v: unknown): string => hexOf(sha256(canonical(v)));
const leafHash = (leafCore: unknown): string => hexOf(sha256(`ark-tapleaf-v1:${canonical(leafCore)}`));
const branchHash = (l: string, r: string): string => hexOf(sha256(`ark-tapbranch-v1:${l}:${r}`));

export interface TapLeaf { role: Role; tapLeafHash: string; leafCore: Record<string, unknown> }

function policyLeaf(role: Role, policyExpression: string, extra: Record<string, unknown>): TapLeaf {
  const leafCore = { version: 1, role, scriptFamily: "taproot_miniscript_policy_shape", policyExpression, ...extra };
  return { role, tapLeafHash: leafHash(leafCore), leafCore };
}

export interface ReserveLeafContext {
  aspKey: string; mintKey: string; challengeKey: string;
  exitDelay: number; forfeitDelay: number;
  keysetId: string; reserveSats: number;          // this round: K_n and A_n
  priorIssuanceRoot: string; priorBurnRoot: string; // last round's books
  utxorefPolicyId: string;
}

/** The reserve VTXO's tapscript tree: Ark's leaves plus the three that make the books on-chain-committed. */
export function reserveTapLeaves(c: ReserveLeafContext): TapLeaf[] {
  const booksHash = hexOf(sha256(`ecash-reserve:${c.keysetId}:${c.reserveSats}`));
  return [
    policyLeaf("cooperative_round", `and_v(v:pk(${c.aspKey}),pk(${c.mintKey}))`,
      { requiredSigners: ["asp", "mint"], stateBindingFields: ["vtxoCommitmentId", "arkRoundId"], notes: "Roll the reserve into the next round." }),
    policyLeaf("asp_forfeit_guard", `and_v(v:older(${c.forfeitDelay}),pk(${c.aspKey}))`,
      { requiredSigners: ["asp"], relativeTimelockBlocks: c.forfeitDelay, stateBindingFields: ["vtxoCommitmentId", "utxorefPolicyId"], notes: "ASP forfeit or slash guard for UTXORef challenge routing." }),
    policyLeaf("utxoref_challenge_publication", `and_v(v:pk(${c.challengeKey}),sha256(${c.utxorefPolicyId}))`,
      { requiredSigners: ["utxoref_challenger"], stateBindingFields: ["utxorefPolicyId", "challengeWindowBlocks"], notes: "Challenge publication path." }),
    policyLeaf("ecash_reserve_leaf", `and_v(v:pk(${c.mintKey}),and_v(v:older(${c.exitDelay}),sha256(${booksHash})))`,
      { requiredSigners: ["mint"], relativeTimelockBlocks: c.exitDelay, keysetId: c.keysetId, reserveSats: String(c.reserveSats),
        stateBindingFields: ["keysetId", "reserveSats"], notes: "Binds this round's keyset to the reserve amount behind it." }),
    policyLeaf("ecash_coupon_issuance", `and_v(v:pk(${c.challengeKey}),sha256(${c.priorIssuanceRoot}))`,
      { requiredSigners: ["utxoref_challenger"], stateBindingFields: ["priorIssuanceRoot"], notes: "Last round's issuance sum-tree root." }),
    policyLeaf("ecash_coupon_redemption", `and_v(v:pk(${c.challengeKey}),sha256(${c.priorBurnRoot}))`,
      { requiredSigners: ["utxoref_challenger"], stateBindingFields: ["priorBurnRoot"], notes: "Last round's burn sum-tree root." }),
  ];
}

/** One step of the path, in the field shape UTXO-Ref's deriveTaprootPathProof emits, so the commitments agree. */
export interface PathStep { level: number; siblingSide: "left" | "right"; siblingNodeKind: "leaf" | "branch"; siblingRole: Role | null; siblingHash: string }
export interface TapPath { root: string; selectedTapLeafHash: string; path: PathStep[]; pathCommitment: string }

/** Same pairing rule as UTXO-Ref's deriveTaprootPathProof: pair adjacent nodes, carry an odd tail up unchanged. */
export function tapPath(leaves: readonly TapLeaf[], role: Role): TapPath {
  let idx = leaves.findIndex((l) => l.role === role);
  if (idx < 0) throw new Error(`no leaf for role ${role}`);
  type Node = { nodeKind: "leaf" | "branch"; role: Role | null; hash: string };
  let level: Node[] = leaves.map((l) => ({ nodeKind: "leaf", role: l.role, hash: l.tapLeafHash }));
  const path: PathStep[] = [];
  let levelIndex = 0;
  while (level.length > 1) {
    const sib = idx % 2 === 0 ? (idx + 1 < level.length ? level[idx + 1] : null) : level[idx - 1];
    if (sib) path.push({ level: levelIndex, siblingSide: idx % 2 === 0 ? "right" : "left", siblingNodeKind: sib.nodeKind, siblingRole: sib.role, siblingHash: sib.hash });
    const next: Node[] = [];
    for (let i = 0; i < level.length; i += 2) {
      next.push(i + 1 < level.length ? { nodeKind: "branch", role: null, hash: branchHash(level[i].hash, level[i + 1].hash) } : level[i]);
    }
    idx = Math.floor(idx / 2);
    level = next;
    levelIndex += 1;
  }
  if (path.length > MAX_TAPROOT_PATH_DEPTH) throw new Error("path exceeds max depth");
  const selectedTapLeafHash = leaves.find((l) => l.role === role)!.tapLeafHash;
  const core = { algorithm: "ark_tapbranch_v1_structural_sha256", maxDepth: MAX_TAPROOT_PATH_DEPTH, selectedLeafRole: role, selectedTapLeafHash, taprootLeafRoot: level[0].hash, pathDepth: path.length, path };
  return { root: level[0].hash, selectedTapLeafHash, path, pathCommitment: hashCanonical(core) };
}

export function verifyTapPath(leafHashHex: string, path: readonly PathStep[], root: string): boolean {
  let h = leafHashHex;
  for (const s of path) h = s.siblingSide === "left" ? branchHash(s.siblingHash, h) : branchHash(h, s.siblingHash);
  return h === root;
}

// Cairo-side arithmetic, reproduced from ark_zk_miniscript_proof.js so a claim here is a prover input there.
const FELT_PRIME = (1n << 251n) + 17n * (1n << 192n) + 1n;
const felt = (v: bigint): bigint => mod(v, FELT_PRIME);
export const mix = (l: bigint, r: bigint): bigint => felt(l * 31n + r * 17n + 7n);
const limbs = (hex32: string): { hi: bigint; lo: bigint } => {
  if (!/^[0-9a-f]{64}$/i.test(hex32)) throw new Error("expected 32-byte hex");
  return { hi: BigInt("0x" + hex32.slice(0, 32)), lo: BigInt("0x" + hex32.slice(32)) };
};
const mixHash = (hex32: string): bigint => { const { hi, lo } = limbs(hex32); return mix(hi, lo); };

export interface Claim {
  protocol: "ark_zk_miniscript_manifest_binding_claim";
  manifestId: string; taprootRoot: string; selectedLeafHash: string;
  selectedLeafRole: Role; selectedLeafRoleCode: number;
  taprootPathCommitment: string; taprootPathDepth: number; taprootPathFold: string;
  taprootPathSiblings: Array<{ siblingHash: string; siblingSide: "left" | "right"; siblingSideCode: 0 | 1 }>;
  settlementHash: string; amountSats: string; exitDelay: number;
  bindingCommitment: string;
}

/** Fold the path in the field (what the Cairo program recomputes), padded to the fixed depth. */
export function pathFold(selectedLeafHash: string, path: readonly PathStep[]): { fold: bigint; siblings: Claim["taprootPathSiblings"] } {
  let fold = mixHash(selectedLeafHash);
  const siblings: Claim["taprootPathSiblings"] = path.map((s) => {
    const sib = mixHash(s.siblingHash);
    fold = s.siblingSide === "left" ? mix(sib, fold) : mix(fold, sib);
    return { siblingHash: s.siblingHash, siblingSide: s.siblingSide, siblingSideCode: s.siblingSide === "left" ? 1 : 0 };
  });
  while (siblings.length < MAX_TAPROOT_PATH_DEPTH) siblings.push({ siblingHash: "0".repeat(64), siblingSide: "right", siblingSideCode: 0 });
  return { fold, siblings };
}

export function computeBinding(f: { manifestId: string; taprootRoot: string; selectedLeafHash: string; taprootPathCommitment: string; taprootPathFold: bigint; settlementHash: string; roleCode: number; amountSats: number; exitDelay: number }): bigint {
  const policyPair = mix(mixHash(f.manifestId), mixHash(f.taprootRoot));
  const pathPair = mix(mixHash(f.taprootPathCommitment), f.taprootPathFold);
  const leafPair = mix(mixHash(f.selectedLeafHash), BigInt(f.roleCode));
  const policyLeaf_ = mix(mix(policyPair, pathPair), leafPair);
  const settlementDelay = mix(mix(mixHash(f.settlementHash), BigInt(f.amountSats)), BigInt(f.exitDelay));
  return mix(policyLeaf_, settlementDelay);
}

export function buildClaim(manifestId: string, leaves: readonly TapLeaf[], role: Role, settlementHash: string, amountSats: number, exitDelay: number): Claim {
  const tp = tapPath(leaves, role);
  const { fold, siblings } = pathFold(tp.selectedTapLeafHash, tp.path);
  const roleCode = ROLE_CODES[role];
  const binding = computeBinding({ manifestId, taprootRoot: tp.root, selectedLeafHash: tp.selectedTapLeafHash, taprootPathCommitment: tp.pathCommitment, taprootPathFold: fold, settlementHash, roleCode, amountSats, exitDelay });
  return {
    protocol: "ark_zk_miniscript_manifest_binding_claim",
    manifestId, taprootRoot: tp.root, selectedLeafHash: tp.selectedTapLeafHash,
    selectedLeafRole: role, selectedLeafRoleCode: roleCode,
    taprootPathCommitment: tp.pathCommitment, taprootPathDepth: tp.path.length, taprootPathFold: "0x" + fold.toString(16),
    taprootPathSiblings: siblings,
    settlementHash, amountSats: String(amountSats), exitDelay,
    bindingCommitment: "0x" + binding.toString(16),
  };
}

// ───────────────────────────── Sum trees for the books ─────────────────────────────

/** Root of a sum-Merkle tree over (hash, amount) entries: commits to the set and its total at once. */
export function sumRoot(entries: ReadonlyArray<{ h: string; amount: number }>): { root: string; total: number } {
  if (entries.length === 0) return { root: "0".repeat(64), total: 0 };
  let level = entries.map((e) => ({ h: hexOf(sha256(`leaf:${e.h}:${e.amount}`)), sum: e.amount }));
  while (level.length > 1) {
    const next: typeof level = [];
    for (let i = 0; i < level.length; i += 2) {
      if (i + 1 < level.length) { const sum = level[i].sum + level[i + 1].sum; next.push({ h: hexOf(sha256(`node:${level[i].h}:${level[i + 1].h}:${sum}`)), sum }); }
      else next.push(level[i]);
    }
    level = next;
  }
  return { root: level[0].h, total: level[0].sum };
}

// ───────────────────────────── The server as mint ─────────────────────────────

export interface CashParams {
  exitDelay: number;        // owner_csv_exit delay, blocks
  forfeitDelay: number;     // asp_forfeit_guard delay, blocks
  challengeWindow: number;  // Δ for the referee
  roundBlocks: number;      // round length
}
export const DEFAULT_CASH: CashParams = { exitDelay: 144, forfeitDelay: 2000, challengeWindow: 144, roundBlocks: 6 };

export interface Leaf { id: string; kind: "user" | "reserve"; owner: string; value: number; round: number; forfeited: boolean; exited: boolean }

interface Books {
  issued: Array<{ B_: string; C_: string; amount: number }>;
  burned: Array<{ Y: string; amount: number }>;
  issuedTotal: number; burnedTotal: number;
  dead: boolean;
}

export interface RoundReport {
  round: number; keysetId: string;
  reserve: number;          // A_n: the reserve leaf's value at close
  issued: number; burned: number;
  outstanding: number;      // issued − burned under keyset n: redeemable through round n+1
  expired: number;          // remainder of keyset n−1, which dies at this close
  liveLiabilities: number;  // everything still redeemable after this close (= outstanding)
  issuanceRoot: string; burnRoot: string; vtxoTreeRoot: string;
  reportHash: string;
}

export type RedeemFailure = "unknown_keyset" | "dead_keyset" | "bad_signature" | "double_spend" | "reserve_short";

export class ArkCash {
  readonly params: CashParams;
  round = 0;
  height = 0;
  halted = false;
  /** Operator capital available to front Lightning and to back claims it sells. */
  capital: number;
  readonly reports: RoundReport[] = [];
  private readonly keysets = new Map<number, Keyset>();
  private readonly books = new Map<number, Books>();
  private readonly leaves = new Map<string, Leaf>();
  private readonly nullifiers = new Set<string>();
  private reserveId = "";
  private nextLeaf = 0;
  /** Dishonest switches, for the tests that show what each one does to the public record. */
  readonly misbehave = { unbackedSales: false };

  constructor(capital: number, params: CashParams = DEFAULT_CASH) {
    this.capital = capital;
    this.params = params;
    this.openRound(0);
  }

  // ── rounds ──

  private openRound(carry: number): void {
    this.round += 1;
    this.keysets.set(this.round, newKeyset(this.round));
    this.books.set(this.round, { issued: [], burned: [], issuedTotal: 0, burnedTotal: 0, dead: false });
    const r: Leaf = { id: `r${this.round}`, kind: "reserve", owner: "mint", value: carry, round: this.round, forfeited: false, exited: false };
    this.leaves.set(r.id, r);
    this.reserveId = r.id;
  }

  get keyset(): PublicKeyset { return publicKeyset(this.keysets.get(this.round)!); }
  keysetFor(round: number): PublicKeyset | undefined { const ks = this.keysets.get(round); return ks && publicKeyset(ks); }
  get reserve(): number { return this.leaves.get(this.reserveId)!.value; }
  private get R(): Leaf { return this.leaves.get(this.reserveId)!; }

  /** Everything the mint still owes on coupons it has recorded: keysets n and n−1. Public. */
  liveLiabilities(): number {
    let s = 0;
    for (const [, b] of this.books) if (!b.dead) s += b.issuedTotal - b.burnedTotal;
    return s;
  }
  /** The comparator an honest challenger evaluates at any height: cap ≤ reserve, in UTXO-Ref's terms. */
  invariantHolds(): boolean { return this.liveLiabilities() <= this.reserve; }
  /** Per keyset, burns cannot exceed issuance; honoring an off-books coupon would break this. */
  booksConsistent(): boolean { for (const [, b] of this.books) if (b.burnedTotal > b.issuedTotal) return false; return true; }

  /** The mint publishes its issuance log continuously; a holder checks membership right after issuance. */
  issuanceLog(round: number): ReadonlyArray<{ B_: string; C_: string; amount: number }> { return this.books.get(round)?.issued ?? []; }

  closeRound(): RoundReport {
    this.assertLive();
    const n = this.round;
    const cur = this.books.get(n)!;
    const prev = this.books.get(n - 1);
    let expired = 0;
    if (prev && !prev.dead) { expired = prev.issuedTotal - prev.burnedTotal; prev.dead = true; }
    const outstanding = cur.issuedTotal - cur.burnedTotal;
    const issuance = sumRoot(cur.issued.map((e) => ({ h: e.B_, amount: e.amount })));
    const burns = sumRoot(cur.burned.map((e) => ({ h: e.Y, amount: e.amount })));
    const vtxoTreeRoot = this.vtxoTreeRoot();
    const core = { round: n, keysetId: this.keysets.get(n)!.id, reserve: this.reserve, issued: cur.issuedTotal, burned: cur.burnedTotal, outstanding, expired, liveLiabilities: outstanding, issuanceRoot: issuance.root, burnRoot: burns.root, vtxoTreeRoot };
    const report: RoundReport = { ...core, reportHash: hashCanonical(core) };
    this.reports.push(report);
    // The reserve rolls: expired float stays in it as a buffer rather than leaving with the server.
    const carry = this.reserve;
    this.R.forfeited = true;
    this.openRound(carry);
    this.height += this.params.roundBlocks;
    return report;
  }

  // ── leaves ──

  private assertLive(): void { if (this.halted) throw new Error("server halted"); }

  /** Board or receive: a user leaf with unilateral exit in the current round. */
  board(owner: string, value: number): string {
    this.assertLive();
    if (!Number.isInteger(value) || value <= 0) throw new Error("value must be a positive integer");
    const l: Leaf = { id: `v${this.nextLeaf++}`, kind: "user", owner, value, round: this.round, forfeited: false, exited: false };
    this.leaves.set(l.id, l);
    return l.id;
  }

  leaf(id: string): Readonly<Leaf> | undefined { return this.leaves.get(id); }
  userLeaves(owner?: string): Readonly<Leaf>[] {
    return [...this.leaves.values()].filter((l) => l.kind === "user" && !l.forfeited && !l.exited && (owner === undefined || l.owner === owner));
  }

  /** Root over the round's live leaves (user and reserve), standing in for the round transaction's commitment. */
  vtxoTreeRoot(): string {
    const ids = [...this.leaves.values()].filter((l) => l.round === this.round && !l.forfeited && !l.exited).map((l) => this.leafCommitment(l));
    return sumRoot(ids.map((h) => ({ h, amount: 0 }))).root;
  }
  leafCommitment(l: Leaf): string { return hashCanonical({ id: l.id, kind: l.kind, owner: l.owner, value: l.value, round: l.round }); }
  /** Membership of a live leaf in the current round root. A forfeited, exited or other-round leaf is not a member. */
  isMember(id: string): boolean {
    const l = this.leaves.get(id);
    return !!l && l.round === this.round && !l.forfeited && !l.exited;
  }

  // ── issuance: the only two ways supply grows ──

  private issue(blinded: Blinded[], backedBy: number): BlindSig[] {
    const total = blinded.reduce((s, b) => s + b.amount, 0);
    if (total !== backedBy) throw new Error("issuance must equal the value backing it");
    const ks = this.keysets.get(this.round)!;
    const b = this.books.get(this.round)!;
    return blinded.map((m) => {
      const sig = blindSign(ks, m);
      b.issued.push({ B_: ser(m.B_), C_: ser(sig.C_), amount: m.amount });
      b.issuedTotal += m.amount;
      return sig;
    });
  }

  /** Forfeit a user leaf into the reserve and receive coupons for its value. The holder gives up unilateral exit for bearer form. */
  leafToCoupons(leafId: string, blinded: Blinded[]): BlindSig[] {
    this.assertLive();
    const l = this.leaves.get(leafId);
    if (!l || l.kind !== "user" || l.forfeited || l.exited) throw new Error("leaf not live");
    if (l.round !== this.round) throw new Error("leaf must be refreshed into the current round first");
    l.forfeited = true;
    this.R.value += l.value;
    return this.issue(blinded, l.value);
  }

  /**
   * Sell coupons for a Lightning payment. The operator backs them from its own capital before they exist,
   * so Lightning never changes supply. With `misbehave.unbackedSales` the operator skips the backing,
   * which is the inflation the comparator exists to catch.
   */
  sellCoupons(blinded: Blinded[]): BlindSig[] {
    this.assertLive();
    const total = blinded.reduce((s, b) => s + b.amount, 0);
    if (!this.misbehave.unbackedSales) {
      if (total > this.capital) throw new Error("operator cannot back the sale");
      this.capital -= total;
      this.R.value += total;
    }
    return this.issue(blinded, total);
  }

  /** Off the books: sign without recording or backing. Detectable by the holder; see hiddenIssuanceProof. */
  issueOffBooks(blinded: Blinded[]): BlindSig[] {
    this.assertLive();
    const ks = this.keysets.get(this.round)!;
    return blinded.map((m) => blindSign(ks, m));
  }

  // ── redemption ──

  /** Validate and burn. Fails atomically: nothing is recorded unless every input passes. */
  private burn(inputs: readonly Coupon[]): RedeemFailure | null {
    const seen = new Set<string>();
    for (const c of inputs) {
      const ks = this.keysets.get(c.round);
      if (!ks) return "unknown_keyset";
      if (this.books.get(c.round)!.dead) return "dead_keyset";
      if (!mintVerify(ks, c)) return "bad_signature";
      const Y = ser(hashToCurve(c.secret));
      if (this.nullifiers.has(Y) || seen.has(Y)) return "double_spend";
      seen.add(Y);
    }
    for (const c of inputs) {
      const Y = ser(hashToCurve(c.secret));
      this.nullifiers.add(Y);
      const b = this.books.get(c.round)!;
      b.burned.push({ Y, amount: c.amount });
      b.burnedTotal += c.amount;
    }
    return null;
  }

  /** Swap: burn inputs, issue outputs under the current keyset. Conservation is exact. */
  swap(inputs: readonly Coupon[], outputs: Blinded[]): { ok: true; sigs: BlindSig[] } | { ok: false; reason: RedeemFailure | "conservation" } {
    this.assertLive();
    const inV = couponValue(inputs), outV = outputs.reduce((s, b) => s + b.amount, 0);
    if (inV !== outV) return { ok: false, reason: "conservation" };
    const fail = this.burn(inputs);
    if (fail) return { ok: false, reason: fail };
    return { ok: true, sigs: this.issue(outputs, outV) };
  }

  /** Burn coupons into a user leaf in the current round: the holder's route back to unilateral exit. */
  couponsToLeaf(inputs: readonly Coupon[], owner: string): { ok: true; leafId: string } | { ok: false; reason: RedeemFailure } {
    this.assertLive();
    const v = couponValue(inputs);
    if (v > this.reserve) return { ok: false, reason: "reserve_short" }; // the reserve leaf cannot go negative: this is the run
    const fail = this.burn(inputs);
    if (fail) return { ok: false, reason: fail };
    this.R.value -= v;
    return { ok: true, leafId: this.board(owner, v) };
  }

  /** Pay a Lightning invoice with coupons: the operator fronts the HTLC and recovers it from the reserve. */
  payLightning(inputs: readonly Coupon[]): { ok: true } | { ok: false; reason: RedeemFailure | "no_capital" } {
    this.assertLive();
    const v = couponValue(inputs);
    if (v > this.capital) return { ok: false, reason: "no_capital" };
    if (v > this.reserve) return { ok: false, reason: "reserve_short" };
    const fail = this.burn(inputs);
    if (fail) return { ok: false, reason: fail };
    this.R.value -= v;      // reserve pays the operator back
    return { ok: true };
  }

  // ── fraud proofs and the referee ──

  /**
   * A holder shows a coupon the mint signed but never recorded: valid DLEQ under the round key, and the
   * blinded message, which anyone holding the coupon can rebuild from (secret, r), absent from the log.
   * Any watcher can check it; Script cannot. A wallet that will not accept a coupon failing this check
   * is the only defense against off-books issuance that the mint later honors (see the tests).
   */
  hiddenIssuanceProof(c: Coupon): boolean {
    const pk = this.keysetFor(c.round);
    if (!pk || !verifyCouponOffline(c, pk)) return false;
    const B_ = ser(add(hashToCurve(c.secret), mul(c.r, G)));
    return !this.issuanceLog(c.round).some((e) => e.B_ === B_);
  }

  /** The reserve VTXO's tapscript tree for the current round, carrying last round's books. */
  reserveLeaves(keys: { aspKey: string; mintKey: string; challengeKey: string; utxorefPolicyId: string }): TapLeaf[] {
    const prior = this.reports[this.reports.length - 1];
    return reserveTapLeaves({
      ...keys, exitDelay: this.params.exitDelay, forfeitDelay: this.params.forfeitDelay,
      keysetId: this.keysets.get(this.round)!.id, reserveSats: this.reserve,
      priorIssuanceRoot: prior?.issuanceRoot ?? "0".repeat(64), priorBurnRoot: prior?.burnRoot ?? "0".repeat(64),
    });
  }

  /** Bond the report in the optimistic game. The statement is the comparator on two public numbers. */
  referee(report: RoundReport, bond: number, params: EscrowParams): Escrow {
    const e = new Escrow(bond, params, this.height);
    e.assert(this.height, report.liveLiabilities <= report.reserve);
    return e;
  }

  // ── the server disappears ──

  halt(): void { this.halted = true; }

  /** Unilateral exit of a live user leaf after the exit delay. Available whether or not the server is alive. */
  exitUnilateral(leafId: string): number {
    const l = this.leaves.get(leafId);
    if (!l || l.kind !== "user" || l.forfeited || l.exited) throw new Error("leaf not live");
    l.exited = true;
    return l.value;
  }

  /** What a vanished server walks away with: the reserve leaf, which is exactly the recorded float plus any buffer. */
  serverTake(): number { return this.reserve; }
}
