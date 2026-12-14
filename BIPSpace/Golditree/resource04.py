"""GOLD-04: offline arithmetic-only resource screening and public timing.
Run from Golditree/ after building public_bench04. No network or wallets.
"""
import json
import platform
import statistics
import subprocess
import time
from pathlib import Path
import gold02
import gold03


def capacity():
    # Pinned P2ST + LeafScript: initial arguments only, script/path excluded.
    item_cap, count_cap, script_cap = 520, 1000, 10000
    rows = []
    for reserved in (0, 1, 2, 8, 16, 64, 128, 256, 999, 1000):
        cap = item_cap * (count_cap - reserved)
        rows.append({'other_arguments': reserved, 'raw_payload_ceiling_bytes': cap})
    # Spiral's verifier README reports these sizes; the wrapped proof is approximate.
    samples = [
        {'profile': 'four-row trace script', 'quantity': 'script', 'bytes': 296},
        {'profile': 'reported no-CAT permutation script', 'quantity': 'script', 'bytes': 572228},
        {'profile': 'illustrative 1.1 MB wrapped proof', 'quantity': 'initial payload', 'bytes': 1100000},
    ]
    for s in samples:
        limit = script_cap if s['quantity'] == 'script' else item_cap * count_cap
        s.update(limit_bytes=limit, passes_necessary_size_condition=s['bytes'] <= limit)
    assert [s['passes_necessary_size_condition'] for s in samples] == [True, False, False]
    # Exact ceiling formula for any number of reserved slots. Verify boundaries.
    for k in range(count_cap+1):
        cap = item_cap * (count_cap-k)
        assert (cap + item_cap - 1)//item_cap + k == count_cap
        assert (cap+1 + item_cap - 1)//item_cap + k == count_cap+1
    return {'script_cap_bytes':script_cap,'initial_argument_item_cap_bytes':item_cap,
            'initial_argument_count_cap':count_cap,'reserved_slot_cases':count_cap+1,
            'selected_capacity_rows':rows,'source_reported_profiles':samples}


def main():
    native = json.loads(subprocess.check_output([str(Path(__file__).resolve().with_name('public_bench04'))], text=True))
    assert native['group_order_fixture'] and native['public_signature_vectors'] == len(gold02.SIGS)
    assert len(native['samples_ns']) == 2 and all(len(s)==21 for s in native['samples_ns'])
    py = []
    for v in gold02.SIGS:
        assert gold02.verify_fixture(*v)
        a=[]
        for _ in range(21):
            t=time.perf_counter_ns(); assert gold02.verify_fixture(*v); a.append(time.perf_counter_ns()-t)
        py.append(a)
    return {'campaign':'GOLD-04','platform':platform.system()+' '+platform.machine(),
            'python':platform.python_version(),'native':native,'python_samples_ns':py,
            'median_ns':{'native':[int(statistics.median(a)) for a in native['samples_ns']],
                         'python':[int(statistics.median(a)) for a in py]},
            'prior_conformance':gold03.conformance(),'capacity':capacity()}


if __name__ == '__main__':
    print(json.dumps(main(),indent=2))
