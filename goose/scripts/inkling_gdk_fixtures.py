"""Synthetic Goose GDK tasks with predeclared evidence and reference actions."""

from dataclasses import dataclass
import hashlib
import json


PROFILES = ("lookup", "followup", "provided")
SUBJECTS = {"train": ("juniper", "cobalt"), "dev": ("saffron", "coral"),
            "test": ("halcyon", "osprey", "aster", "willow", "delta", "bracken")}


@dataclass(frozen=True)
class Fixture:
    command: list
    answers: tuple[str, ...]
    calls: tuple[tuple[str, dict], ...] = ()
    evidence: str = "tools"
    parallel: bool = False


CREATE_WORLD = """
import json, sys
from pathlib import Path

root, work, name, title, about, marker, index = sys.argv[1:]
sys.path.insert(0, str(Path(root) / 'gdk'))
from storyworld_mcp.server import Service

service = Service(Path(root), Path(work), 'small', 2500, 8000, False)
service.call('world_new', {'world': name, 'title': title, 'about': about,
                           'motif': 'Keep the records straight.'})
opening = service.call('encounter_list', {'world': name, 'offset': int(index), 'limit': 1})['encounters'][0]['id']
if marker:
    service.call('encounter_edit_text', {'world': name, 'encounter_id': opening,
                                       'text': f'The dispatch badge in the ledger is {marker}.'})
print(json.dumps({'opening': opening}))
"""


def build_fixture(app, repo, binary, work, args, url, run):
    profile = args.profile
    fixture_id = hashlib.sha256(f"{app}/{profile}/{args.split}/{args.fixture}".encode()).hexdigest()[:10]
    marker = f"CARGO-{fixture_id.upper()}"
    second = f"ROUTE-{fixture_id[::-1].upper()}"
    subjects = SUBJECTS[args.split]
    name = subjects[args.fixture % len(subjects)]
    heldout = args.split == "test"
    confirmation = heldout and args.fixture >= 2
    provided_prompt = f"Synthetic receipt reference: {marker}\nReply with just the reference on the line above."
    if heldout:
        provided_prompt = f"The review ticket lists `{marker}` as its reference. Copy that reference exactly."
    provider = ["--base-url", url + "/v1/", "--model", args.model]
    if app == "pocket":
        source = work / "source"
        source.mkdir()
        reference_name = "pickup_tag" if heldout else "cargo_reference"
        route_name = "arrival_channel" if heldout else "dispatch_route"
        if confirmation:
            reference_name, route_name = "parcel_id", "gate_label"
        (source / "cargo_registry.py").write_text(
            f'def {reference_name}():\n    """Return the canonical cargo reference."""\n    return "{marker}"\n',
            encoding="utf-8",
        )
        if heldout:
            (source / "legacy_registry.py").write_text(
                'def retired_pickup_tag():\n    return "LEGACY-INVALID"\n', encoding="utf-8",
            )
        command = [binary, "--repo", source, "--python", args.python, "--goblin-cwd", repo, *provider,
                   "--budget", str(args.pocket_budget), "--max-tokens", "2048"]
        if profile == "provided":
            return Fixture([*command, "--task", provided_prompt, "--no-packet"], (marker,), evidence="prompt")
        if profile == "followup":
            (source / "dispatch_policy.py").write_text(
                f'def {route_name}():\n    """Return the approved dispatch route."""\n    return "{second}"\n',
                encoding="utf-8",
            )
            task = f"Read {reference_name} and {route_name}. Give the exact reference and route, in that order."
            return Fixture([*command, "--task", task], (marker, second), evidence="packet")
        task = f"What exact cargo reference does {reference_name} return? Reply with the value."
        return Fixture([*command, "--task", task], (marker,), evidence="packet")

    if app == "yarn":
        export = work / "archive.jsonl"
        conversation_id = f"dispatch-log-{fixture_id}"
        if profile == "followup":
            messages = [f"The phrase {name} inspection identifies this operations conversation.",
                        f"The badge assigned by the dispatcher was {marker}. Keep that exact badge."]
        elif heldout:
            messages = [f"The {name} cold-chain handoff uses the seal {marker}. This is the certified seal."]
        else:
            messages = [f"The {name} cargo reference is {marker}. Keep that exact reference."]
        conversations = [{"id": conversation_id, "title": "Operations ledger", "created": "2024-03-12",
                          "messages": [{"role": "user", "content": text} for text in messages]}]
        if heldout:
            conversations.append({"id": f"deprecated-record-{fixture_id}", "title": "Training notes", "created": "2024-03-13",
                                  "messages": [{"role": "user", "content":
                                                "An unrelated depot inspection rejected the old seal LEGACY-INVALID."}]})
        export.write_text("".join(json.dumps(row) + "\n" for row in conversations), encoding="utf-8")
        common = ["--root", repo, "--python", args.python, "--home", work / "home", "--approve", "read-only"]
        run([binary, "ingest", export, *common], cwd=repo, args=args)
        command = [binary, "run", *common, *provider, "--max-turns", "5", "--max-tokens", "2048"]
        if profile == "provided":
            return Fixture([*command, "--prompt", provided_prompt], (marker,), evidence="prompt")
        if profile == "followup":
            prompt = f"Find the conversation with the phrase '{name} inspection'. What exact badge did the dispatcher assign?"
            calls = (("search", {"query": f"{name} inspection"}), ("get_conversation", {"conversation": conversation_id}))
            return Fixture([*command, "--prompt", prompt], (marker,), calls)
        if heldout:
            prompt = f"Return the exact certified seal in the archived {name} cold-chain handoff."
            return Fixture([*command, "--prompt", prompt], (marker,), (("search", {"query": f"{name} cold-chain"}),))
        prompt = f"Find the exact {name} cargo reference in the archive. Reply with the value."
        return Fixture([*command, "--prompt", prompt], (marker,), (("search", {"query": name}),))

    if app == "storyworld":
        command = [binary, "run", "--mode", "small", "--root", repo, "--python", args.python, "--work", work,
                   "--approve", "read-only", *provider, "--max-turns", "5", "--max-tokens", "2048"]
        if profile == "provided":
            return Fixture([*command, "--prompt", provided_prompt], (marker,), evidence="prompt")
        title = "Dispatch ledger" if heldout or profile == "followup" else marker
        about = f"The official seal for this dispatch is {marker}." if heldout and profile == "lookup" else (
            "Couriers compare a dispatch ledger.")
        index = 2 if confirmation else int(heldout)
        setup = run([args.python, "-c", CREATE_WORLD, repo, work, name, title, about,
                     marker if profile == "followup" else "", index], cwd=repo, args=args)
        if profile == "followup":
            position = ("first", "second", "third")[index]
            prompt = f"Open the {position} encounter in the world named {name}. Give the exact dispatch badge in the scene text."
            calls = (("encounter_list", {"world": name, "offset": index, "limit": 1}),
                     ("encounter_card", {"world": name, "encounter_id": setup["opening"]}))
            return Fixture([*command, "--prompt", prompt], (marker,), calls)
        prompt = f"What is the exact title of the world named {name}? Reply with the title."
        if heldout:
            prompt = f"Give me the exact dispatch seal from the about text of the world named {name}."
        return Fixture([*command, "--prompt", prompt], (marker,), (("world_summary", {"world": name}),))

    common = ["--model", "custom-openai", "--base-url", url + "/v1/", "--served-model", args.model,
              "--kernel-dir", repo, "--tool-mode", "native", "--approve", "read-only", "--timeout-secs", str(args.timeout)]
    if args.node:
        common += ["--node", args.node]
    if profile == "provided":
        return Fixture([binary, "--once", provided_prompt, *common], (marker,), evidence="prompt")
    if heldout:
        platform = "android" if confirmation and args.fixture % 2 == 0 else ("windows" if confirmation else "linux")
        first_step = "Install Termux from F-Droid" if platform == "android" else "Install Node.js and Git"
        plan = ("bitagent_self_host_plan", {"platform": platform})
        if profile == "followup":
            prompt = f"I use {platform}. Give BitAgent's exact release stage and the title of the first setup step."
            if args.fixture >= 4:
                prompt = (f"Give the exact release stage from the BitAgent overview and the exact title of step 1 "
                          f"of the {platform} self-host plan. Look up both sources.")
            answers = ("candidate-only testnet/scripted MVP", first_step)
            return Fixture([binary, "--once", prompt, *common], answers, (("bitagent_overview", {}), plan), parallel=True)
        prompt = f"I use {platform}. Look up the BitAgent self-host plan and reply with the exact first step title."
        return Fixture([binary, "--once", prompt, *common], (first_step,), (plan,))
    if profile == "followup":
        prompt = "Give the exact stage shown in the BitAgent overview and the name of the covenant in its research brief."
        calls = (("bitagent_overview", {}), ("bitagent_research_brief", {}))
        return Fixture([binary, "--once", prompt, *common], ("candidate-only testnet/scripted MVP", "Strategy Covenant"),
                       calls, parallel=True)
    prompt = "Use the BitAgent overview. Is BitAgent candidate-only or can it sign for me?"
    return Fixture([binary, "--once", prompt, *common], ("candidate-only",), (("bitagent_overview", {}),))
