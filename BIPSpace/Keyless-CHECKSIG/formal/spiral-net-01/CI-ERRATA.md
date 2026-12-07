# Preparation CI errata

Initial [run 47768693343](https://github.com/patrickdugan/Spiral/actions/runs/47768693343) passed all seven mock RPC tests and the scope guard but failed a textual assertion because the pinned private Signet README has Markdown bold emphasis around `not`. Normalize that emphasis before the literal scope assertion; all exact source hashes, network boundaries, fixtures and observation code remain unchanged. No real node was contacted.
