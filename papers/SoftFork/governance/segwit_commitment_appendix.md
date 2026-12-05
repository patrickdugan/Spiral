# Technical appendix: witness commitment placement and partial proofs

## Scope

BIP141 requires a qualifying coinbase output with script prefix 6a24aa21a9ed followed by a 32-byte hash when witness data requires a commitment; the highest output index matching the pattern selects it. The script may contain additional bytes. Other outputs may follow it. See [BIP141](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki).

In [issue #8307](https://github.com/bitcoin/bitcoin/issues/8307), Mark Friedenbach proposed a strict final-data location for midstate-compressed proofs; Gregory Maxwell identified existing mining hardware compatibility, and other contributors discussed P2Pool and alternative commitments. Maxwell's [April 2017 message](https://www.mail-archive.com/bitcoin-dev%40lists.linuxfoundation.org/msg05055.html) reports accommodating forced payout addresses in the design. Neither discussion establishes the exact revision where the original change was made. BIP145's template requirements concern miner behavior, not a universal consensus restriction.

## Counterfactual

Define a hypothetical stricter rule C: when a witness commitment is required, the last output script ends at its selected commitment, with a specified exact encoding and no trailing bytes after it except the four-byte transaction locktime in the non-witness serialization. The exact C specification would need careful design to ensure that every C-valid block is BIP141-valid. Restrict to well-formed coinbases with a required commitment; optional-commitment cases must be handled separately.

Let T be the stripped coinbase serialization; L = |T|. Its txid is SHA256(SHA256(T)). A verifier of a simple SHA-256 prefix-compression witness can receive a 32-byte chaining state after a full 64-byte-aligned prefix, a suffix, and the prefix length required to reconstruct padding. A Merkle branch connects the resulting txid to the block header. This witness alone does not authenticate transaction parsing or the existence of a valid preimage for a supplied state. The proof's trust and soundness model must explicitly address those questions, including the validity of the referenced block and binding to the intended transaction.

Assuming the 38-byte script prefix/commitment is immediately followed by four bytes of locktime, the relevant tail occupies 42 bytes. Choose k = floor((L-42)/64), then suffix length r = L - 64k lies between 42 and 105 bytes inclusive. A raw state-plus-tail encoding uses 74–137 bytes before length fields and other metadata. This is a conditional size bound, not a complete proof of the proposed verifier's security. A transaction with k=0 can simply be sent in full; there is no compression benefit in that case.

Under the deployed rule, proving the consensus-selected commitment from an arbitrary suffix is complicated by output parsing and later matching outputs. The suffix can contain a pattern that resembles a commitment within another field. A verifier needs sufficient authenticated structure to identify the actual selected output; full stripped coinbase bytes with a verified Merkle path provide one straightforward baseline under a valid-block assumption. More sophisticated authenticated parsing or recursive proof systems are distinct alternatives and may reduce communication even under existing rules.

## Benchmarks to run

For L in {128,256,512,1024,2048,4096}, compare full serialization against state-plus-tail byte cost for C; report exact serialization and any overhead. Use synthetic fixtures first, then raw historical coinbases with pinned block hashes, stratified by coinbase size and number of outputs. Verify selection against Bitcoin Core consensus logic. Negative fixtures should include a matching prefix at a lower index, trailing output, trailing script bytes, pattern nested in pushdata, malformed length encoding, and wrong commitment. For each candidate verifier, document validation assumptions, parser constraints, hash assumptions, bytes transmitted and proving/verification costs.

The primary estimand is incremental proof cost under explicitly matched proof systems and assumptions. Do not claim that BIP141 inherently requires a full coinbase in every proof system. Compare hardware and pool compatibility costs separately. A finding of larger proof size does not establish that the original accommodation was an inferior overall engineering choice.

Status: analytical bound only; no historical header corpus or cryptographic soundness proof has been executed in this revision.
