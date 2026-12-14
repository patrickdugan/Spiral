# GOLD-06: complete RFC9496 Appendix B reference replay and independent qualification harness

Date: 2026-12-15. Parent: e02758dfdf4c744011bbf78dc1e6b6ffe82c45bb. Partial qualification. Golditree draft pins remain unchanged. This campaign concentrates on standard public group fixtures and reproducibility. It does not add signing, transaction, wallet or network functionality.

## Executed checks

The GOLD-02 and GOLD-03 Python source blobs were independently verified locally against their remote pins. GOLD-06 adds the public RFC9496 Appendix B.3 element-derivation fixtures and canonical encoding checks to the existing affine educational reference. All Appendix B.1–B.3 examples now pass:

| Check | Passed |
|---|---:|
| Generator multiples decoded against expected group elements | 16/16 |
| Generator decode/encode exact byte round trip | 16/16 |
| Generator scalar multiplication encoded against expected bytes | 16/16 |
| Invalid encodings rejected (three classes) | 21/21 |
| B.3 element derivation group equality | 7/7 |
| B.3 canonical output bytes | 7/7 |
| B.3 expected output decode/encode | 7/7 |
| Golditree public Schnorr448 signatures | 2/2 |

There are 44 distinct RFC Appendix B fixtures, with several checks per fixture. B.3 uses the seven 112-byte public input strings and expected 56-byte outputs published in [RFC9496 Appendix B.3](https://www.rfc-editor.org/rfc/rfc9496.html#appendix-B.3), not generated expected outputs. The code follows the group encoding and derivation definitions in sections 5.2 and 5.3. The two constituent map outputs also satisfy the extended-coordinate relation and the affine curve equation in every tested case. This is finite known-answer evidence, not a complete proof of group correctness or signature security.

## Independent library and Lean gate

A separate Node harness calls the independently maintained noble-curves 2.0.0 group APIs for the full public RFC fixture set and both Golditree tuples, and the library's BIP340 verifier on the same two public secp256k1 tuples used in GOLD-05. It includes a 31-repeat rotated-order ordinary timing loop after conformance. This is intended as a same-library JavaScript comparison, not a native libsecp256k1 benchmark or a maintained implementation of Golditree's complete signature scheme.

The harness passed Node 22.16.0 syntax checking and its Python fixture source produced the expected 16/21/7/2 fixture counts. Execution stopped before conformance with ERR_MODULE_NOT_FOUND for @noble/curves. Neither noble package is installed, and npm registry DNS failed in the container. The source tags, commits, APIs and declared dependency versions were checked via GitHub and recorded in pins06.json; downloaded package artifact integrity has not been checked. Independent-library results and timings remain unmeasured.

Lean 4.34.1's official release asset URL and SHA-256 were obtained from its release metadata and pinned. Lean, Lake and Elan remain absent locally. Gold02.lean is unchanged and still awaits kernel elaboration and axiom audit. The pinned release is for Linux x86_64. This is a provisioning choice, not a claim of a completed proof replay.

## Reproduce

From this directory, Python assertions must be enabled:

```sh
python3 gold06.py
node --check independent06.mjs
# On a provisioned host, install the exact declared npm versions without lifecycle scripts:
npm install --ignore-scripts --no-audit --no-fund --package-lock=false
node independent06.mjs
# With Lean 4.34.1 installed from the pinned release:
lean Gold02.lean
```

Compare the first command's output to receipt06.json. The local executed Python source blob is c945a45b103f9c22eda60abd90586f3622c61cb3; its deterministic receipt blob is 3750596ea28d0ea88481afd2606b69c70c201832. The syntax-checked Node source blob is 833028d77bce390fc83404a74d2dfa9b8c6f806a. The root, BIPSpace and Golditree AGENTS.md lookups returned 404. All three files were checked before the repository update.

## Remaining qualification

The independent maintained-library conformance, native cost calibration, actual Lean replay and full application execution gates remain open. GOLD-05's reference medians are unchanged. A real Lean kernel exit status and axiom output, plus independently executed public-vector receipts, are required before recording those gates as passed. All six complete BIP Sieve gates remain open. No upstream submission or main branch change.
