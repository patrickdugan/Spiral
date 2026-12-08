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
    if base.get("profile") != adapter.get("profile"):
        raise ValueError("arms differ in profile")
    if base["results"].keys() != adapter["results"].keys():
        raise ValueError("arms use different apps")
    results = [*base["results"].values(), *adapter["results"].values()]
    metrics = (*METRICS, "calls_after_evidence") if all("calls_after_evidence" in row for row in results) else METRICS
    rows = {}
    for app, old in base["results"].items():
        new = adapter["results"][app]
        if "error" in old or "error" in new:
            raise ValueError(f"{app} has an incomplete run")
        rows[app] = {"base_passed": old["passed"], "adapter_passed": new["passed"],
                     **{key: {"base": old[key], "adapter": new[key], "delta": new[key] - old[key]}
                        for key in metrics}}
    totals = {key: {arm: sum(row[key][arm] for row in rows.values()) for arm in ("base", "adapter")}
              for key in metrics}
    both_tokens = {arm: totals["prompt_tokens"][arm] + totals["completion_tokens"][arm] for arm in ("base", "adapter")}
    totals["all_tokens"] = both_tokens
    for metric in totals.values():
        metric["delta"] = metric["adapter"] - metric["base"]
    return {"split": base["split"], "fixture": base["fixture"], "profile": base.get("profile", "lookup"),
            "apps": rows, "totals": totals,
            "regressions": [app for app, row in rows.items() if row["base_passed"] and not row["adapter_passed"]]}


def combine(pairs):
    identifiers = {(pair["split"], pair["fixture"], pair["profile"]) for pair in pairs}
    splits = {pair["split"] for pair in pairs}
    metrics = pairs[0]["totals"].keys()
    apps = pairs[0]["apps"].keys()
    if len(splits) != 1 or len(identifiers) != len(pairs):
        raise ValueError("a suite must use distinct fixtures from one split")
    if any(pair["totals"].keys() != metrics or pair["apps"].keys() != apps for pair in pairs):
        raise ValueError("suite pairs use different metrics or apps")
    totals = {key: {arm: sum(pair["totals"][key][arm] for pair in pairs) for arm in ("base", "adapter", "delta")}
              for key in metrics}
    passes = {arm: sum(row[f"{arm}_passed"] for pair in pairs for row in pair["apps"].values())
              for arm in ("base", "adapter")}
    return {"split": next(iter(splits)), "count": len(pairs) * len(apps), "passed": passes, "totals": totals,
            "pairs": pairs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("adapter", type=Path)
    parser.add_argument("additional_pairs", type=Path, nargs="*")
    args = parser.parse_args()
    if len(args.additional_pairs) % 2:
        parser.error("provide a base and adapter summary for each additional pair")
    summaries = [json.loads(path.read_text(encoding="utf-8"))
                 for path in [args.base, args.adapter, *args.additional_pairs]]
    pairs = [compare(base, adapter) for base, adapter in zip(summaries[::2], summaries[1::2])]
    print(json.dumps(pairs[0] if len(pairs) == 1 else combine(pairs), indent=2))


if __name__ == "__main__":
    main()
