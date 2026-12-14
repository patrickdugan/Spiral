"""Fixed public RFC9496 B.1--B.3 fixtures; offline educational arithmetic.
No private inputs, signing, transaction or network interface.
"""
import json
import sys
import gold02 as ref
import gold03 as prior

# RFC9496 Appendix B.3 public input/output pairs, December 2023.
DERIVATION = '''
cbb8c991fd2f0b7e1913462d6463e4fd2ce4ccdd28274dc2ca1f4165 d5ee6cdccea57be3416e166fd06718a31af45a2f8e987e301be59ae6 673e963001dbbda80df47014a21a26d6c7eb4ebe0312aa6fffb8d1b2 6bc62ca40ed51f8057a635a02c2b8c83f48fa6a2d70f58a1185902c0
0c709c96 07dbb01c 94513358 745b7c23 953d03b3 3e39c723 4e268d1d 6e24f340 14ccbc22 16b965dd 231d5327 e591dc3c 0e8844cc fd568848
b6d8da654b13c3101d6634a231569e6b85961c3f4b460a08ac4a5857 069576b64428676584baa45b97701be6d0b0ba18ac28d443403b4569 9ea0fbd1164f5893d39ad8f29e48e399aec5902508ea95e33bc1e9e4 620489d684eb5c26bc1ad1e09aba61fabc2cdfee0b6b6862ffc8e55a
76ab794e 28ff1224 c727fa10 16bf7f1d 329260b7 218a39ae a2fdb17d 8bd91190 17b093d6 41cedf74 328c3271 84dc6f2a 64bd90ed dccfcdab
36a69976c3e5d74e4904776993cbac27d10f25f5626dd45c51d15dcf 7b3e6a5446a6649ec912a56895d6baa9dc395ce9e34b868d9fb2c1fc 72eb6495702ea4f446c9b7a188a4e0826b1506b0747a6709f37988ff 1aeb5e3788d5076ccbb01a4bc6623c92ff147a1e21b29cc3fdd0e0f4
c8d7ac38 4143500e 50890a1c 25d64334 3accce58 4caf2544 f9249b2b f4a69210 82be0e7f 3669bb5e c24535e6 c45621e1 f6dec676 edd8b664
d5938acbba432ecd5617c555a6a777734494f176259bff9dab844c81 aadcf8f7abd1a9001d89c7008c1957272c1786a4293bb0ee7cb37cf3 988e2513b14e1b75249a5343643d3c5e5545a0c1a2a4d3c685927c38 bc5e5879d68745464e2589e000b31301f1dfb7471a4f1300d6fd0f99
62beffc6 b8ee11cc d79dbaac 8f0252c7 50eb052b 192f41ee ecb12f29 79713b56 3caf7d22 588eca5e 80995241 ef963e7a d7cb7962 f343a973
4dec58199a35f531a5f0a9f71a53376d7b4bdd6bbd2904234a8ea65b bacbce2a542291378157a8f4be7b6a092672a34d85e473b26ccfbd4c dc6739783dc3f4f6ee3537b7aed81df898c7ea0ae89a15b5559596c2 a5eeacf8b2b362f3db2940e3798b63203cae77c4683ebaed71533e51
f4ccb31d 263731ab 88bed634 304956d2 603174c6 6da38742 053fa37d d902346c 3862155d 68db63be 87439e3d 68758ad7 268e239d 39c4fd3b
df2aa1536abb4acab26efa538ce07fd7bca921b13e17bc5ebcba7d1b 6b733deda1d04c220f6b5ab35c61b6bcb15808251cab909a01465b8a e3fc770850c66246d5a9eae9e2877e0826e2b8dc1bc08009590bc677 8a84e919fbd28e02a0f9c49b48dc689eb5d5d922dc01469968ee81b5
7e79b00e 8e0a76a6 7c0040f6 2713b8b8 c6d6f05e 9c6d0259 2e8a22ea 896f5dea cc7c7df5 ed42beae 6fedb900 0285b482 aa504e27 9fd49c32
e9fb440282e07145f1f7f5ecf3c273212cd3d26b836b41b02f108431 488e5e84bd15f2418b3d92a3380dd66a374645c2a995976a015632d3 6a6c2189f202fc766e1c82f50ad9189be190a1f0e8f9b9e69c9c18cc 98fdd885608f68bf0fdedd7b894081a63f70016a8abf04953affbefa
20b171cb 16be977f 15e013b9 752cf86c 54c631c4 fc8cbf7c 03c4d3ac 9b8e8640 e7b0e930 0b987fe0 ab504466 9314f6ed 1650ae03 7db853f1
'''
P, D = ref.P, ref.D
C = ref.even(pow(-D, (P+1)//4, P))
CI = pow(C,-1,P)


def ratio(u,v):
    u,v = u%P,v%P
    z = u*pow(u*v%P,(P-3)//4,P)%P
    return v*z*z%P == u, ref.even(z)


def encode(point):
    x,y = point
    t = x*y%P
    u = (x+t)*(x-t)%P
    _,i = ratio(1,u*(1-D)*x*x)
    a = ref.even(i*u*C)
    return ref.even((1-D)*i*x*(CI*a-t)).to_bytes(56,'little')


def map_public(b):
    assert len(b)==56
    t = ref.le(b)%P
    r = -t*t%P
    u = D*(r-1)%P
    v = (u+1)*(u-r)%P
    square,z = ratio(1-2*D,(r+1)*v)
    z = z if square else t*z%P
    s = z*(r+1)%P
    w0,w1,w2 = 2*ref.even(s), (s*s+1)%P, (s*s-1)%P
    w3 = (z*s*(r-1)*(1-2*D)+(1 if square else -1))%P
    X,Y,Z,T = w0*w3%P,w2*w1%P,w1*w3%P,w0*w2%P
    assert X*Y%P == Z*T%P and Z
    zi = pow(Z,-1,P)
    x,y = X*zi%P,Y*zi%P
    assert (x*x+y*y-1-D*x*x*y*y)%P == 0
    return x,y


def fixtures():
    raw = prior.lines(DERIVATION)
    assert len(raw)==14
    pairs=list(zip(raw[::2],raw[1::2]))
    assert all(len(x)==112 and len(y)==56 for x,y in pairs)
    return {'multiples':[x.hex() for x in ref.MULTIPLES+prior.lines(prior.MORE)],
            'invalid':[x.hex() for x in [b+b'\xff'*28 for b in prior.lines(prior.NONCANONICAL)]+prior.lines(prior.NEGATIVE)+prior.lines(prior.NONSQUARE)],
            'derivation':[[x.hex(),y.hex()] for x,y in pairs],
            'schnorr448':[[v.hex() for v in case] for case in ref.SIGS]}


def run():
    f=fixtures()
    baseline=prior.conformance()
    g=ref.decode(ref.G)
    for i,h in enumerate(f['multiples']):
        b=bytes.fromhex(h)
        assert encode(ref.decode(b))==b
        assert encode(ref.mul(i,g))==b
    for ih,oh in f['derivation']:
        b,out=bytes.fromhex(ih),bytes.fromhex(oh)
        q=ref.add(map_public(b[:56]),map_public(b[56:]))
        assert ref.eq(q,ref.decode(out))
        assert encode(q)==out
        assert encode(ref.decode(out))==out
    assert all(ref.verify_fixture(*v) for v in ref.SIGS)
    return {'prior_conformance':baseline,'generator_decode_encode':16,
            'generator_multiply_encode':16,'derivation_group_equality':7,
            'derivation_canonical_encoding':7,'derivation_decode_encode':7,
            'schnorr448_public_vectors':2}


if __name__=='__main__':
    if sys.argv[1:]==['--fixtures']:
        print(json.dumps(fixtures(),indent=2))
    elif not sys.argv[1:]:
        print(json.dumps(run(),indent=2))
    else:
        raise SystemExit('expected no arguments or --fixtures')
