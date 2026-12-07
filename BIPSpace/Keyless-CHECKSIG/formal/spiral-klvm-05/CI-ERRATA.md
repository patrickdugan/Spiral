# CI errata

[Initial run 47757889569](https://github.com/patrickdugan/Spiral/actions/runs/47757889569): evidence passed, all theorem statements elaborated, but the strict axiom audit rejected Classical.choice in four declarations (twistRange, intermediateRange, resultRange, allNumeric). Two unused-premise warnings also violated the exact output-line guard. The repair unfolds the fixed modulus, proves individual arithmetic inequalities explicitly, and marks the intentionally unused congruence premises. No proposition, source pin, arithmetic model, or finite test changed.
