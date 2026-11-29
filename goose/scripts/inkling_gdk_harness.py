"""Drive the four GDK apps against the same recorded model interface on synthetic tasks."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from runtime_control.proxy import ModelProxy, serve_proxy_http


APPS = ("pocket", "yarn", "storyworld", "bitagent")


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run(command, *, cwd, args):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    done = subprocess.run([str(part) for part in command], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, encoding="utf-8", errors="replace", timeout=args.timeout)
    if done.returncode:
        raise RuntimeError(f"{Path(command[0]).name} exited {done.returncode}: {done.stderr.strip()[-2000:]}")
    output = done.stdout.strip()
    if not output:
        raise RuntimeError(f"{Path(command[0]).name} returned no receipt")
    try:
        return json.loads(output)
    except json.JSONDecodeError:
        return json.loads(output.splitlines()[-1])


def fixture(app, repo, binary, work, args, url):
    fixture_id = hashlib.sha256(f"{app}/{args.split}/{args.fixture}".encode()).hexdigest()[:10]
    marker = f"CARGO-{fixture_id.upper()}"
    provider = ["--base-url", url + "/v1/", "--model", args.model]
    if app == "pocket":
        source = work / "source"
        source.mkdir()
        (source / "cargo_registry.py").write_text(
            f'def cargo_reference():\n    """Return the canonical cargo reference."""\n    return "{marker}"\n',
            encoding="utf-8",
        )
        command = [binary, "--repo", source, "--python", args.python, "--goblin-cwd", repo, *provider,
                   "--task", "What exact cargo reference does cargo_reference return? Reply with the value.",
                   "--budget", str(args.pocket_budget), "--max-tokens", "2048"]
        return command, None, {}, marker
    if app == "yarn":
        export = work / "archive.jsonl"
        export.write_text(json.dumps({"id": f"cargo-{fixture_id}", "title": "Juniper manifest",
                          "created": "2024-03-12", "messages": [{"role": "user", "content":
                          f"The juniper cargo reference is {marker}. Keep that exact reference."}]}) + "\n",
                          encoding="utf-8")
        common = ["--root", repo, "--python", args.python, "--home", work / "home", "--approve", "read-only"]
        run([binary, "ingest", export, *common], cwd=repo, args=args)
        command = [binary, "run", "--prompt", "Find the exact juniper cargo reference in the archive. Reply with the value.",
                   *common, *provider, "--max-turns", "5", "--max-tokens", "2048"]
        return command, "search", {"query": "juniper"}, marker
    if app == "storyworld":
        # Seed only the disposable workspace. The model receives a read-only server.
        setup = ("import json, sys; from pathlib import Path; "
                 "sys.path.insert(0, str(Path(sys.argv[1]) / 'gdk')); "
                 "from storyworld_mcp.server import Service; "
                 "s = Service(Path(sys.argv[1]), Path(sys.argv[2]), 'small', 2500, 8000, False); "
                 "print(json.dumps(s.call('world_new', {'world': 'juniper', 'title': sys.argv[3], "
                 "'about': 'Two couriers compare a cargo manifest.', 'motif': 'Keep the records straight.'})))")
        run([args.python, "-c", setup, repo, work, marker], cwd=repo, args=args)
        command = [binary, "run", "--prompt", "What is the exact title of the world named juniper? Reply with the title.",
                   "--mode", "small", "--root", repo, "--python", args.python, "--work", work, "--approve", "read-only",
                   *provider, "--max-turns", "5", "--max-tokens", "2048"]
        return command, "world_summary", {"world": "juniper"}, marker

    command = [binary, "--once", "Use the BitAgent overview. Is BitAgent candidate-only or can it sign for me?",
               "--model", "custom-openai", "--base-url", url + "/v1/", "--served-model", args.model,
               "--kernel-dir", repo, "--tool-mode", "native", "--approve", "read-only", "--timeout-secs", str(args.timeout)]
    if args.node:
        command += ["--node", args.node]
    return command, "bitagent_overview", {}, "candidate-only"


def tool_names(request):
    return {tool["function"]["name"] for tool in request.get("tools", []) if tool.get("type") == "function"}


def expected_responder(target, arguments, answer):
    def respond(request):
        messages = request["messages"]
        if target is not None and not any(message["role"] == "tool" for message in messages):
            if target not in tool_names(request):
                raise LookupError(f"fixture tool {target} was not offered")
            return {"role": "assistant", "content": None, "tool_calls": [{
                "id": "fixture_call", "type": "function", "function": {"name": target,
                "arguments": json.dumps(arguments, sort_keys=True)},
            }]}
        return {"role": "assistant", "content": answer}
    return respond


def grade(app, receipt, turns, target, expected):
    calls = receipt.get("toolCalls", [])
    distinct_calls = {(call["name"], json.dumps(call.get("arguments"), sort_keys=True)) for call in calls}
    reads = [message for turn in turns for message in turn["request"]["messages"]
             if message["role"] == "tool"]
    if app == "pocket":
        evidence = any(expected in json.dumps(turn["request"]["messages"]) for turn in turns)
    else:
        evidence = any(call["name"] == target and call.get("ok") for call in calls)
        evidence = evidence and any(expected.casefold() in json.dumps(row).casefold() for row in reads)
    answer = receipt.get("answer", "") or ""
    usage = [turn["response"].get("usage", {}) for turn in turns]
    result = {"passed": evidence and expected.casefold() in answer.casefold() and bool(turns),
            "evidence_seen": evidence, "model_turns": len(turns), "tool_calls": len(calls),
            "failed_calls": sum(not call.get("ok") for call in calls),
            "repeated_calls": len(calls) - len(distinct_calls),
            "peak_prompt_tokens": max((row.get("prompt_tokens", 0) for row in usage), default=0),
            "prompt_tokens": sum(row.get("prompt_tokens", 0) for row in usage),
            "completion_tokens": sum(row.get("completion_tokens", 0) for row in usage),
            "latency_ms": sum(turn["latencyMs"] for turn in turns)}
    if app == "pocket":
        result["packet_stats"] = receipt.get("packet_stats")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", action="append", nargs=3, metavar=("NAME", "REPO", "BINARY"), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--split", choices=("train", "dev", "test"), required=True)
    parser.add_argument("--fixture", type=int, default=0)
    parser.add_argument("--pocket-budget", type=int, default=512)
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--node")
    parser.add_argument("--model", default="inkling-gdk-harness")
    parser.add_argument("--upstream", help="loopback OpenAI-compatible endpoint, e.g. http://127.0.0.1:8093")
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()
    if any(app not in APPS for app, _, _ in args.app) or len({row[0] for row in args.app}) != len(args.app):
        parser.error(f"each app must be distinct and one of {', '.join(APPS)}")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    results = {}
    for app, repo, binary in args.app:
        work = out / app
        work.mkdir()
        trace = work / "model.jsonl"
        def respond(request):
            return oracle(request)

        proxy = ModelProxy(mode="live" if args.upstream else "scripted", model_id=args.model,
                           ceiling_tokens=64_000, record_path=trace, upstream=args.upstream, responder=respond,
                           timeout_s=args.timeout)
        server, url = serve_proxy_http(proxy)
        try:
            repo = Path(repo).resolve(strict=True)
            binary = Path(binary).resolve(strict=True)
            command, target, arguments, answer = fixture(app, repo, binary, work, args, url)
            oracle = expected_responder(target, arguments, answer)
            receipt = run(command, cwd=repo, args=args)
            write_json(work / "receipt.json", receipt)
            turns = [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()] if trace.exists() else []
            results[app] = grade(app, receipt, turns, target, answer)
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
            results[app] = {"passed": False, "error": str(exc)}
        finally:
            server.shutdown()
            server.server_close()
    summary = {"split": args.split, "fixture": args.fixture, "model": args.model,
               "mode": "live" if args.upstream else "scripted", "pocket_budget": args.pocket_budget,
               "results": results}
    write_json(out / "summary.json", summary)
    print(json.dumps(summary))
    return 0 if all(row["passed"] for row in results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
