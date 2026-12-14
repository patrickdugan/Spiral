"""RFC9496 B.1/B.2 public known answers and fixed-profile fee accounting.
Uses the pinned GOLD-02 educational reference, not a production library.
No signing, wallets, transaction generation, or network operations.
"""
import json
import platform
import statistics
import time
import gold02 as ref

# RFC 9496 Appendix B.1, B.2 (December 2023), public test fixture data.
# https://www.rfc-editor.org/rfc/rfc9496.html#appendix-B
MORE = '''
1c5bbecf 4741dfaa e79db72d face00ea aac502c2 060934b6 eaaeca6a 20bd3da9 e0be8777 f7d02033 d1b15884 232281a4 1fc7f80e ed04af5e
86ff0182 d40f7f9e db786251 5821bd67 bfd6165a 3c44de95 d7df79b8 779ccf64 60e3c68b 70c16aaa 280f2d7b 3f22d745 b97a8990 6cfc476c
502bcb68 42eb06f0 e49032ba e87c554c 031d6d4d 2d7694ef bf9c468d 48220c50 f8ca2884 3364d70c ee92d6fe 246e6144 8f9db980 8b3b2408
0c9810f1 e2ebd389 caa78937 4d780079 74ef4d17 227316f4 0e578b33 6827da3f 6b482a47 94eb6a39 75b971b5 e1388f52 e91ea2f1 bcb0f912
20d41d85 a18d5657 a2964032 1563bbd0 4c2ffbd0 a37a7ba4 3a4f7d26 3ce26faf 4e1f74f9 f4b590c6 9229ae57 1fe37fa6 39b5b8eb 48bd9a55
e6b4b8f4 08c7010d 0601e7ed a0c309a1 a42720d6 d06b5759 fdc4e1ef e22d076d 6c44d42f 508d67be 462914d2 8b8edce3 2e709430 5164af17
be88bbb8 6c59c13d 8e9d09ab 98105f69 c2d1dd13 4dbcd3b0 863658f5 3159db64 c0e139d1 80f3c89b 8296d0ae 324419c0 6fa87fc7 daaf34c1
a456f936 9769e8f0 8902124a 0314c7a0 6537a06e 32411f4f 93415950 a17badfa 7442b621 7434a3a0 5ef45be5 f10bd7b2 ef8ea00c 431edec5
186e452c 4466aa43 83b4c002 10d52e79 22dbf977 1e8b47e2 29a9b7b7 3c8d10fd 7ef0b6e4 1530f91f 24a3ed9a b71fa38b 98b2fe47 46d51d68
4ae7fdca e9453f19 5a8ead5c be1a7b96 99673b52 c40ab279 27464887 be53237f 7f3a21b9 38d40d0e c9e15b1d 5130b13f fed81373 a53e2b43
841981c3 bfeec3f6 0cfeca75 d9d8dc17 f46cf010 6f2422b5 9aec580a 58f34227 2e3a5e57 5a055ddb 051390c5 4c24c6ec b1e0aceb 075f6056
'''
NONCANONICAL = '''
8e24f838 059ee9fe f1e20912 6defe53d cd74ef9b 6304601c 6966099e
86fcc721 2bd4a0b9 80928666 dc28c444 a605ef38 e09fb569 e28d4443
866d54bd 4c4ff41a 55d4eefd beca73cb d653c7bd 3135b383 708ec0bd
4a380ccd ab9c8636 4a89e77a 464d64f9 157538cf dfa686ad c0d5ece4
f22d9d4c 945dd44d 11e0b1d3 d3d358d9 59b4844d 83b08c44 e659d79f
8cdffc68 1aa99e9c 818c8ef4 c3808b58 e86acdef 1ab68c84 77af185b
0e1c12ac 7b5920ef fbd044e8 97c57634 e2d05b5c 27f8fa3d f8a086a1
'''
NEGATIVE = '''
15141bd2 121837ef 71a0016b d11be757 507221c2 6542244f 23806f3f d3496b7d 4c368262 76f3bf5d eea2c60c 4fa4cec6 9946876d a497e795
455d3802 38434ab7 40a56267 f4f46b7d 2eb2dd8e e905e51d 7b0ae8a6 cb2bae50 1e67df34 ab21fa45 946068c9 f233939b 1d9521a9 98b7cb93
810b1d8e 8bf3a9c0 23294bbf d3d905a9 7531709b dc0f4239 0feedd70 10f77e98 686d400c 9c86ed25 0ceecd9d e0a18888 ffecda0f 4ea1c60d
d3af9cc4 1be0e5de 83c0c627 3bedcb93 51970110 044a9a41 c7b9b226 7cdb9d7b f4dc9c2f db8bed32 87818460 4f1d9944 305a8df4 274ce301
9312bcab 09009e43 30ff89c4 bc1e9e00 0d863efc 3c863d3b 6c507a40 fd2cdefd e1bf0892 b4b5ed97 80b91ed1 398fb4a7 344c605a a5efda74
53d11bce 9e62a29d 63ed82ae 93761bdd 76e38c21 e2822d6e bee5eb1c 5b8a03ea f9df749e 2490eda9 d8ac27d1 f71150de 93668074 d18d1c3a
697c1aed 3cd88585 15d4be8a c158b229 fe184d79 cb2b06e4 9210a6f3 a7cd537b cd9bd390 d96c4ab6 a4406da5 d9364072 6285370c fa95df80
'''
NONSQUARE = '''
58ad4871 5c9a1025 69b68b88 362a4b06 45781f5a 19eb7e59 c6a4686f d0f0750f f42e3d7a f1ab38c2 9d69b670 f3125891 9c9fdbf6 093d06c0
8ca37ee2 b15693f0 6e910cf4 3c4e32f1 d5551dda 8b1e48cb 6ddd55e4 40dbc7b2 96b60191 9a4e4069 f59239ca 247ff693 f7daa42f 086122b1
982c0ec7 f43d9f97 c0a74b36 db0abd9c a6bfb981 23a90782 787242c8 a523cdc7 6df14a91 0d544711 27e7662a 1059201f 902940cd 39d57af5
baa9ab82 d07ca282 b968a911 a6c3728d 74bf2fe2 58901925 787f03ee 4be7e3cb 6684fd1b cfe5071a 9a974ad2 49a4aaa8 ca812642 16c68574
2ed9ffe2 ded67a37 2b181ac5 24996402 c4297062 9db03f5e 8636cbaf 6074b523 d154a7a8 c4472c4c 353ab88c d6fec7da 7780834c c5bd5242
f063769e 4241e76d 815800e4 933a3a14 4327a30e c40758ad 3723a788 388399f7 b3f5d45b 6351eb8e ddefda7d 5bff4ee9 20d338a8 b89d8b63
5a0104f1 f55d152c eb68bc13 81824998 91d90ee8 f09b4003 8ccc1e07 cb621fd4 62f781d0 45732a4f 0bda73f0 b2acf943 55424ff0 388d4b9c
'''


def lines(s):
    return [bytes.fromhex(line) for line in s.strip().splitlines()]


def conformance():
    vectors = ref.MULTIPLES + lines(MORE)
    assert len(vectors) == 16 and all(len(v) == 56 for v in vectors)
    g = ref.decode(ref.G)
    accum = ref.I
    for i, b in enumerate(vectors):
        p = ref.decode(b)
        assert ref.eq(accum, p)
        assert ref.eq(ref.mul(i, g), p)
        accum = ref.add(accum, g)
    groups = {'noncanonical': [b+b'\xff'*28 for b in lines(NONCANONICAL)],
              'negative': lines(NEGATIVE), 'nonsquare': lines(NONSQUARE)}
    for label, group in groups.items():
        assert len(group) == 7
        for b in group:
            assert len(b) == 56
            s = ref.le(b)
            if label == 'noncanonical':
                assert s >= ref.P
            elif label == 'negative':
                assert s < ref.P and s & 1
            else:
                assert s < ref.P and not s & 1
            try:
                ref.decode(b)
            except ValueError as exc:
                assert str(exc) == ('nonsquare' if label == 'nonsquare' else 'encoding')
            else:
                raise AssertionError('public invalid encoding accepted')
    return {'generator_vectors': len(vectors), 'invalid_classes': {k:len(v) for k,v in groups.items()}}


def prefix(n):
    return 1 if n < 253 else 3 if n <= 65535 else 5


def witness_size(items):
    return prefix(len(items)) + sum(prefix(n)+n for n in items)


def resource_profiles():
    # Fixed stripped transaction: version 4, counts 1+1, one empty-scriptSig
    # input 41, one 34-byte-script output 43, locktime 4. Size only.
    base = 94
    def profile(items):
        w = witness_size(items)
        weight = 4*base + 2 + w  # marker and flag
        return {'witness_bytes': w, 'weight': weight, 'vbytes': (weight+3)//4}
    key = profile([64])
    rows = []
    for depth in range(65):
        tap = profile([64, 34, 33+32*depth])
        old = profile([64, 32*depth, 34])
        new = profile([112, 32*depth, 58])
        expected = 35 if depth == 7 else 33
        assert tap['weight']-old['weight'] == expected
        assert new['weight']-old['weight'] == 72
        assert new['weight']-tap['weight'] == 72-expected
        assert new['vbytes']-old['vbytes'] == 18
        rows.append({'depth':depth, 'taproot_script':tap, 'p2st_256':old, 'p2st_448':new})
    return {'stripped_bytes':base, 'taproot_key_path':key, 'depth_cases':len(rows),
            'selected_rows':[rows[d] for d in (0,1,6,7,8,16,64)]}


def benchmark():
    samples = []
    for i, fixture in enumerate(ref.SIGS):
        assert ref.verify_fixture(*fixture)  # warmup
        times = []
        for _ in range(7):
            t = time.perf_counter_ns()
            assert ref.verify_fixture(*fixture)
            times.append(time.perf_counter_ns()-t)
        samples.append({'fixture':i+1, 'samples_ns':times, 'median_ns':int(statistics.median(times))})
    return {'runtime':platform.python_version(), 'platform':platform.system()+' '+platform.machine(),
            'implementation':'GOLD-02 affine Python reference', 'samples':samples}


if __name__ == '__main__':
    print(json.dumps({'conformance':conformance(), 'resource_profiles':resource_profiles(),
                      'reference_benchmark':benchmark()},indent=2))
