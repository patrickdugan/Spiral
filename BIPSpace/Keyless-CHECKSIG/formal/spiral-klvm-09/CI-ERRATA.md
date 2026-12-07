# CI errata

Initial [run 47763709077](https://github.com/patrickdugan/Spiral/actions/runs/47763709077): Lean rejected two `decide` calls for the zero canonical-range base cases because the goal retained a variable or a reducible predicate without an inferred Decidable instance. The Horner arithmetic steps elaborated. Expose the closed integer inequalities and prove the conjunction explicitly. No mathematical statement, source pin, or fixture changes.
