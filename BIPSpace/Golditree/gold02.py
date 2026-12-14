"""Offline public known-answer checks and abstract resource arithmetic.
No signing, secrets, wallet, transaction or network interfaces.
"""
import hashlib
import json
from fractions import Fraction

P = 2**448 - 2**224 - 1
Q = 2**446 - 13818066809895115352007386748515426880336692474882178609894547503885
D = -39081
I = (0, 1)
G = bytes.fromhex('66'*28 + '33'*28)
# Public vectors: BP-WG/bips f0a434d, bip-schnorr448sf.md, Test Vectors.
SIGS = [
    (G, bytes(32), bytes.fromhex('e6f754bb37ff32c95428fe3eb5b18aba3c63cec1a9997c76b8cf3719c3c49611385e2cdc76760dbd02ae0187841ddba2b8faa1819c6c5960a49daa0a83e9382ade31e7d1ae3ed7e10c0854d9df5fd9bcb9056cfd0d30303d56e9ace610abd8c7f2c442d95acc5aad952e2595d68e5833')),
    (bytes.fromhex('00'*28+'fd'+'ff'*27), bytes(range(32)), bytes.fromhex('84f090700ecccac2083176f865cb5a06501b0128ebaa3ea71e67e3be856624abde580c1c30e4904225272b17c7c839b66b566026da75a6fb7c20b58f2b617154ed379ddd2a744c0d16f8ac52d88293cbb6c25de7cf2fda01c3e8435d63e99cda9cd21abae838b74fc3742813cd5c4826')),
]
# RFC9496 Appendix B.1: selected consecutive multiples 0..4.
MULTIPLES = [bytes(56), G, *map(bytes.fromhex, [
    'c898eb4f87f97c564c6fd61fc7e49689314a1f818ec85eeb3bd5514ac816d38778f69ef347a89fca817e66defdedce178c7cc709b2116e75',
    'a0c09bf2ba7208fda0f4bfe3d0f5b29a543012306d43831b5adc6fe7f8596fa308763db15468323b11cf6e4aeb8c18fe44678f44545a69bc',
    'b46f1836aa287c0a5a5653f0ec5ef9e903f436e21c1570c29ad9e5f596da97eeaf17150ae30bcb3174d04bc2d712c8c7789d7cb4fda138f4',
])]
# One public fixture per RFC9496 B.2 rejection class.
INVALID = list(map(bytes.fromhex, [
    '8e24f838059ee9fef1e209126defe53dcd74ef9b6304601c6966099e'+'ff'*28,
    '15141bd2121837ef71a0016bd11be757507221c26542244f23806f3fd3496b7d4c36826276f3bf5deea2c60c4fa4cec69946876da497e795',
    '58ad48715c9a102569b68b88362a4b0645781f5a19eb7e59c6a4686fd0f0750ff42e3d7af1ab38c29d69b670f31258919c9fdbf6093d06c0',
]))


def le(b):
    return int.from_bytes(b, 'little')


def even(x):
    x %= P
    return P-x if x & 1 else x


def decode(b):
    s = le(b)
    if len(b) != 56 or s >= P or s & 1:
        raise ValueError('encoding')
    u1 = (1+s*s) % P
    u2 = (u1*u1-4*D*s*s) % P
    v = u2*u1*u1 % P
    if not v:
        raise ValueError('zero ratio')
    z = pow(v, (P-3)//4, P)
    if v*z*z % P != 1:
        raise ValueError('nonsquare')
    z = even(z)
    c = even(pow(-D, (P+1)//4, P))
    assert c*c % P == -D
    x = even(2*s*z*u1*c)*z*u2*pow(c,-1,P) % P
    y = (1-s*s)*z*u1 % P
    assert (x*x+y*y-1-D*x*x*y*y) % P == 0
    return x,y


def add(a,b):
    x,y = a
    u,v = b
    t = D*x*y*u*v % P
    return ((x*v+y*u)*pow((1+t)%P,-1,P)%P,
            (y*v-x*u)*pow((1-t)%P,-1,P)%P)


def mul(n,a):
    b = I
    while n:
        if n & 1:
            b = add(b,a)
        a = add(a,a)
        n >>= 1
    return b


def eq(a,b):
    return (a[0]*b[1]-a[1]*b[0]) % P == 0


def verify_fixture(pk,m,sig):
    if len(pk) != 56 or len(sig) != 112:
        return False
    try:
        a,r = decode(pk),decode(sig[:56])
    except ValueError:
        return False
    s = le(sig[56:])
    if eq(a,I) or eq(r,I) or s >= Q:
        return False
    tag = hashlib.sha256(b'decaf448/schnorr/challenge').digest()
    transcript = sig[:56]+pk+m
    wide = b''.join(hashlib.sha256(tag+tag+transcript+bytes([i])).digest() for i in range(4))[:112]
    e = le(wide) % Q
    return eq(mul(s,decode(G)),add(r,mul(e,a)))


def run():
    g = decode(G)
    for i,b in enumerate(MULTIPLES):
        assert eq(mul(i,g),decode(b))
    for b in INVALID:
        try:
            decode(b)
        except ValueError:
            pass
        else:
            raise AssertionError('RFC fixture accepted')
    assert eq(mul(Q,g),I)
    for fixture in SIGS:
        assert verify_fixture(*fixture)
    # Check residue-count TV formula with exact rational arithmetic.
    cases = 0
    for n in range(1,129):
        for q in range(1,65):
            counts = [0]*q
            for x in range(n):
                counts[x%q] += 1
            r = n%q
            tv = sum((abs(Fraction(c,n)-Fraction(1,q)) for c in counts),Fraction(0))/2
            assert tv == Fraction(r*(q-r),n*q)
            assert 4*n*tv <= q
            cases += 1
    # Ordinary fee sensitivity: same base, all four possible WU residues.
    rows = []
    for delta in (48,72,1943,1992,4955):
        dvs = [((w+delta+3)//4)-((w+3)//4) for w in range(4)]
        assert min(dvs) == delta//4 and max(dvs) == (delta+3)//4
        rows.append(dict(delta_wu=delta,delta_vbytes_min=min(dvs),delta_vbytes_max=max(dvs),fee_delta_sat_at_10_sat_vb=[10*min(dvs),10*max(dvs)]))
    return dict(rfc9496_multiples=len(MULTIPLES),rfc9496_invalid_encodings=len(INVALID),group_order_check=1,schnorr448_public_vectors=len(SIGS),small_residue_pairs=cases,fee_rounding=rows)


if __name__ == '__main__':
    print(json.dumps(run(),indent=2))
