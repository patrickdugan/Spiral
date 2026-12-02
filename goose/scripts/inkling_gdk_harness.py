"""Drive the four GDK apps against the same recorded model interface on synthetic tasks."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Hermes-v-Goose" / "src"))
from runtime_control.proxy import ModelProxy, serve_proxy_http
from inkling_gdk_fixtures import PROFILES, build_fixture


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


def tool_names(request):
    return {tool["function"]["name"] for tool in request.get("tools", []) if tool.get("type") == "function"}


def expected_responder(fixture):
    def respond(request):
        completed = sum(message["role"] == "tool" for message in request["messages"])
        if completed < len(fixture.calls):
            pending = fixture.calls[completed:] if fixture.parallel else fixture.calls[completed:completed + 1]
            offered = tool_names(request)
            calls = []
            for offset, (target, arguments) in enumerate(pending, start=completed):
                if target not in offered:
                    raise LookupError(f"fixture tool {target} was not offered")
                calls.append({"id": f"fixture_call_{offset}", "type": "function", "function": {
                    "name": target, "arguments": json.dumps(arguments, sort_keys=True),
                }})
            return {"role": "assistant", "content": None, "tool_calls": calls}
        return {"role": "assistant", "content": "\n".join(fixture.answers)}
    return respond


def evidence_text(app, name, content):
    if app == "yarn" and name == "search":
        try:
            result = json.loads(content) if isinstance(content, str) else content
        except json.JSONDecodeError:
            return ""
        if not isinstance(result, dict):
            return ""
        snippets = [snippet["text"] for row in result.get("results", []) for snippet in row.get("snippets", [])]
        # SQLite FTS wraps matched words with [ and ]. A query matching the prefix of a
        # reference can return '[CARGO]-...' for the same exact reference as 'CARGO-...'.
        return "\n".join(snippet.replace("[", "").replace("]", "") for snippet in snippets).casefold()
    return json.dumps(content, ensure_ascii=False).casefold()


def grade(app, receipt, turns, fixture):
    answers = {answer.casefold() for answer in fixture.answers}
    calls = receipt.get("toolCalls", [])
    distinct_calls = {(call["name"], json.dumps(call.get("arguments"), sort_keys=True)) for call in calls}
    calls_by_id = {call["id"]: call for call in calls}
    covered = set(answers) if fixture.evidence == "prompt" else set()
    after_evidence = 0
    observed = set()
    for turn in turns:
        for message in turn["request"]["messages"]:
            call_id = message.get("tool_call_id")
            call = calls_by_id.get(call_id)
            if message["role"] != "tool" or not call or not call.get("ok") or call_id in observed:
                continue
            output = evidence_text(app, call["name"], message.get("content"))
            covered.update(answer for answer in answers if answer in output)
            observed.add(call_id)
        if covered == answers:
            after_evidence += sum(call["id"] in calls_by_id
                                  for choice in turn["response"].get("choices", [])
                                  for call in choice["message"].get("tool_calls") or [])
    messages = [row for turn in turns for row in turn["request"]["messages"]]
    if fixture.evidence in {"prompt", "packet"}:
        roles = {"user"} if fixture.evidence == "prompt" else {"user", "system"}
        source = [row for row in messages if row["role"] in roles]
        evidence = all(answer in json.dumps(source, ensure_ascii=False).casefold() for answer in answers)
    else:
        evidence = covered == answers
    response = turns[-1]["response"].get("choices", []) if turns else []
    clean_answer = bool(response and response[0].get("finish_reason") == "stop")
    answer = (receipt.get("answer", "") or "").casefold()
    usage = [turn["response"].get("usage", {}) for turn in turns]
    result = {"passed": evidence and clean_answer and all(value in answer for value in answers),
            "evidence_seen": evidence, "model_turns": len(turns), "tool_calls": len(calls),
            "failed_calls": sum(not call.get("ok") for call in calls),
            "calls_after_evidence": after_evidence,
            "repeated_calls": len(calls) - len(distinct_calls),
            "peak_prompt_tokens": max((row.get("prompt_tokens", 0) for row in usage), default=0),
            "prompt_tokens": sum(row.get("prompt_tokens", 0) for row in usage),
            "completion_tokens": sum(row.get("completion_tokens", 0) for row in usage),
            "latency_ms": sum(turn["latencyMs"] for turn in turns)}
    if app == "pocket":
        result["packet_stats"] = receipt.get("packet_stats")
    return result


def run_case(app, repo, binary, out, args):
    work = out / app
    work.mkdir()
    trace = work / "model.jsonl"
    upstream = args.app_upstream.get(app, args.upstream)
    proxy = ModelProxy(mode="live" if upstream else "scripted", model_id=args.model,
                       ceiling_tokens=64_000, record_path=trace, upstream=upstream,
                       responder=lambda _: {"role": "assistant", "content": ""}, timeout_s=args.timeout)
    server, url = serve_proxy_http(proxy)
    try:
        repo = Path(repo).resolve(strict=True)
        binary = Path(binary).resolve(strict=True)
        fixture = build_fixture(app, repo, binary, work, args, url, run)
        write_json(work / "fixture.json", {"answers": fixture.answers, "evidence": fixture.evidence,
                                           "reference_calls": fixture.calls, "parallel": fixture.parallel})
        proxy.responder = expected_responder(fixture)
        receipt = run(fixture.command, cwd=repo, args=args)
        write_json(work / "receipt.json", receipt)
        turns = [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()] if trace.exists() else []
        return app, grade(app, receipt, turns, fixture)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        return app, {"passed": False, "error": str(exc)}
    finally:
        server.shutdown()
        server.server_close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", action="append", nargs=3, metavar=("NAME", "REPO", "BINARY"), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--split", choices=("train", "dev", "test"), required=True)
    parser.add_argument("--fixture", type=int, default=0)
    parser.add_argument("--profile", choices=PROFILES, default="lookup")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--pocket-budget", type=int, default=512)
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--node")
    parser.add_argument("--model", default="inkling-gdk-harness")
    parser.add_argument("--upstream", help="loopback OpenAI-compatible endpoint, e.g. http://127.0.0.1:8093")
    parser.add_argument("--app-upstream", action="append", nargs=2, default=[], metavar=("APP", "URL"),
                        help="override the loopback endpoint for one app")
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()
    if any(app not in APPS for app, _, _ in args.app) or len({row[0] for row in args.app}) != len(args.app):
        parser.error(f"each app must be distinct and one of {', '.join(APPS)}")
    app_names = {row[0] for row in args.app}
    overrides = dict(args.app_upstream)
    if len(overrides) != len(args.app_upstream) or not overrides.keys() <= app_names:
        parser.error("each upstream override must name a distinct configured app")
    if overrides and not args.upstream and overrides.keys() != app_names:
        parser.error("either configure a live upstream for every app or use the scripted control")
    args.app_upstream = overrides
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        pending = [pool.submit(run_case, *case, out, args) for case in args.app]
        results = dict(task.result() for task in pending)
    summary = {"split": args.split, "fixture": args.fixture, "profile": args.profile, "model": args.model,
               "mode": "live" if args.upstream or overrides else "scripted", "pocket_budget": args.pocket_budget,
               "upstreams": {app: overrides.get(app, args.upstream) for app in sorted(app_names)},
               "results": results}
    write_json(out / "summary.json", summary)
    print(json.dumps(summary))
    return 0 if all(row["passed"] for row in results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
