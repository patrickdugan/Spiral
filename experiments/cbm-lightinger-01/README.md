# CBM-LIGHTINGER-01

Dependency-free reference campaign for the comparative L2 capital-bound paper.

```sh
node experiments/cbm-lightinger-01/run.mjs > /tmp/lightinger-results.json
diff -u experiments/cbm-lightinger-01/results.json /tmp/lightinger-results.json
```

The exact enumeration covers every subset of the eight triples in a 2x2x2 unit-capacity grant/vault/recipient hypergraph. It compares integer allocations with two-edge layered and all-three pairwise projections and with a half-unit fractional grid. The four parity triples give a twofold gap. The fractional grid is a witness search, not a general LP solver.

The second experiment uses a fixed 32-bit pseudorandom generator seed 20261202, 128 histories in each of three demand regimes, four destinations, 64 arrival ticks, four ticks baseline recovery and a common 76-tick funding horizon. Compute the exact full-service per-trace opening stock for fixed partitions and a fully interchangeable pool under deterministic recovery. Extra hold is 0/2/4/8 ticks; independent bond is 0/25/50 percent of pool stock, rounded up. All customer credits are immediate by construction. The baseline uses hindsight sizing, and the pool assumes fungibility. Funded stock is counted for the common horizon; actual occupation is reported separately. There is no native Lightning traffic, cryptographic proof, Bitcoin transaction, fee or adversarial guarantee in this model.

The final fixture checks individually valid conflicting proposals against a one-unit state and illustrates the requirement for authoritative single-successor fencing.

The same JavaScript campaign function was evaluated in a V8 tool isolate and serialized into run.mjs; results.json is the corresponding receipt. The Node CI replay is a separate gate.

Next: implement a signed epoch snapshot, route-triple membership, exact allocation and unique reservation/release verifier; differential-test native and circuit verification against mutated roots, permissions, claims, fees, replay and conflicting successors. Bind the identical public statement to a funded isolated Core regtest assertion/dispute/recovery graph. Measure separately the native route latency, proof latency, reimbursement delay, capital occupation, independent bonds, and exact spendable successor lineage. Preserve equivalent service and fault guarantees. Do not perform production or mainnet transactions.
