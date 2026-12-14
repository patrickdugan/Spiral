// Fixed public conformance fixtures; independently maintained noble group APIs.
// No secret keys, signing, transactions, or network interfaces.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { decaf448, decaf448_hasher } from '@noble/curves/ed448.js';
import { schnorr } from '@noble/curves/secp256k1.js';

const f = JSON.parse(execFileSync('python3', [fileURLToPath(new URL('./gold06.py', import.meta.url)), '--fixtures'], {encoding:'utf8'}));
const Point = decaf448.Point;
const b = h => Buffer.from(h,'hex');
const hex = x => Buffer.from(x).toString('hex');
const q = (1n<<446n)-13818066809895115352007386748515426880336692474882178609894547503885n;
const le = x => BigInt('0x'+hex(Buffer.from(x).reverse()));
const hash = x => createHash('sha256').update(x).digest();
const tag = hash(Buffer.from('decaf448/schnorr/challenge'));
assert.equal(f.multiples.length,16);
assert.equal(f.invalid.length,21);
assert.equal(f.derivation.length,7);
assert.equal(f.schnorr448.length,2);
for (const [i,h] of f.multiples.entries()) {
  const p=Point.fromBytes(b(h));
  assert.equal(hex(p.toBytes()),h);
  assert.equal(hex(Point.BASE.multiplyUnsafe(BigInt(i)).toBytes()),h);
}
for (const h of f.invalid) assert.throws(()=>Point.fromBytes(b(h)));
for (const [i,o] of f.derivation) assert.equal(hex(decaf448_hasher.deriveToCurve(b(i)).toBytes()),o);
function check448([ph,mh,sh]) {
  const pk=b(ph),msg=b(mh),sig=b(sh),r=sig.subarray(0,56),s=le(sig.subarray(56));
  assert.equal(pk.length,56);assert.equal(sig.length,112);assert.equal(msg.length,32);
  const P=Point.fromBytes(pk),R=Point.fromBytes(r);
  assert(!P.equals(Point.ZERO)&&!R.equals(Point.ZERO)&&s<q);
  const chunks=[0,1,2,3].map(i=>hash(Buffer.concat([tag,tag,r,pk,msg,Buffer.from([i])])));
  const e=le(Buffer.concat(chunks).subarray(0,112))%q;
  assert(Point.BASE.multiplyUnsafe(s).equals(R.add(P.multiplyUnsafe(e))));
}
// BIP340 pinned CSV rows 0 and 1, public fields only.
const k1=[
 ['F9308A019258C31049344F85F89D5229B531C845836F99B08601F113BCE036F9','00'.repeat(32),'E907831F80848D1069A5371B402410364BDF1C5F8307B0084C55F1CE2DCA821525F66A4A85EA8B71E482A74F382D2CE5EBEEE8FDB2172F477DF4900D310536C0'],
 ['DFF1D77F2A671C5F36183726DB2341BE58FEAE1DA2DECED843240F7B502BA659','243F6A8885A308D313198A2E03707344A4093822299F31D0082EFA98EC4E6C89','6896BD60EEAE296DB48A229FF71DFE071BDE413E6D43F917DC8DCF8C78DE33418906D11AC976ABCCB20B091292BFF4EA897EFCB639EA871CFA95F6DE339E4B0A']
];
function checkK1([p,m,s]) { assert(schnorr.verify(b(s),b(m),b(p))); }
for (const v of f.schnorr448) check448(v);
for (const v of k1) checkK1(v);
const samples=Array.from({length:2},()=>[[],[]]);
const methods=[i=>checkK1(k1[i]),i=>check448(f.schnorr448[i])];
for (let n=0;n<31;n++) for (let a=0;a<2;a++) for(let b=0;b<2;b++) {
  const i=(a+n)%2,j=(b+n)%2,t=process.hrtime.bigint();
  methods[j](i);
  samples[i][j].push(Number(process.hrtime.bigint()-t));
}
console.log(JSON.stringify({library:'@noble/curves@2.0.0',node:process.version,
  generator_vectors:16,invalid_vectors:21,derivation_vectors:7,schnorr448_vectors:2,bip340_vectors:2,
  methods:['noble_bip340','noble_decaf448_adapter'],samples_ns:samples},null,2));
