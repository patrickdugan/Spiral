# CI errata

The initial [run 47754562325](https://github.com/patrickdugan/Spiral/actions/runs/47754562325) passed the finite source-shaped audit. Lean rejected two goals because general simplification reassociated the list before the exact extraction lemma matched, and the identifier `protected` is reserved. Restricted the simplifier to the relevant definitions and renamed that local binder to `saved`. No semantic statement, finite fixture, or upstream compiler code changed.

The first repair [run 47754659825](https://github.com/patrickdugan/Spiral/actions/runs/47754659825) retained green evidence and corrected list association, but left two definitional reductions of Option.map unresolved. Use rfl after the exact rewrites. No theorem statements changed.
