"""Compare two live runs of the same Goose GDK fixtures."""

import argparse
import json
from pathlib import Path


METRICS = ("model_turns", "tool_calls", "repeated_calls", "failed_calls", "prompt_tokens", "completion_tokens")


def compare(base, adapter):
    if base["mode"] != "live" or adapter["mode"] != "live":
        raise ValueError("both arms must use a live provider")
    for field in ("split", "fixture", "model", "pocket_budget"):
        if base[field] != adapter[field]:
            raise ValueError(f"arms differ in {field}")
    if base["results"].keys() != adapter["results"].keys():
        raise ValueError("arms use different apps")
    rows = {}
    for app, old in base["results"].items():
        new = adapter["results"][app]
        if "error" in old or "error" in new:
            raise ValueError(f"{app} has an incomplete run")
        rows[app] = {"base_passed": old["passed"], "adapter_passed": new["passed"],
                     **{key: {"base": old[key], "adapter": new[key], "delta": new[key] - old[key]}
                        for key in METRICS}}
    totals = {key: {arm: sum(row[key][arm] for row in rows.values()) for arm in ("base", "adapter")}
              for key in METRICS}
    both_tokens = {arm: totals["prompt_tokens"][arm] + totals["completion_tokens"][arm] for arm in ("base", "adapter")}
    totals["all_tokens"] = both_tokens
    for metric in totals.values():
        metric["delta"] = metric["adapter"] - metric["base"]
    return {"split": base["split"], "fixture": base["fixture"], "apps": rows, "totals": totals,
            "regressions": [app for app, row in rows.items() if row["base_passed"] and not row["adapter_passed"]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("adapter", type=Path)
    args = parser.parse_args()
    base = json.loads(args.base.read_text(encoding="utf-8"))
    adapter = json.loads(args.adapter.read_text(encoding="utf-8"))
    print(json.dumps(compare(base, adapter), indent=2))


if __name__ == "__main__":
    main()
