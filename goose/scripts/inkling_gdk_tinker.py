"""Serve or train free-tier Inkling with native GDK tool transcripts. Run in the Tinker venv."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
import random
from pathlib import Path
import sys
import threading
import uuid

import tinker
from tinker_cookbook import renderers, tokenizer_utils
from tinker_cookbook.renderers.base import TrainOnWhat
from tinker_cookbook.supervised.common import datum_from_model_input_weights
from tinker_cookbook.third_party.openai_compat import openai_messages_to_tinker, tinker_messages_to_openai

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Hermes-v-Goose" / "src"))
from runtime_control.proxy import ModelProxy, serve_proxy_http


FREE_MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
MODEL_ID = "inkling-gdk-harness"
EFFORT = 0.2
CONTEXT = 64_000
DEFAULT_MAX_TOKENS = 4096


def messages_for(request, target=None):
    messages = openai_messages_to_tinker([*request["messages"], *([target] if target is not None else [])])
    if tools := request.get("tools"):
        first = next((i for i, message in enumerate(messages)
                      if message["role"] not in {"system", "developer"}), len(messages))
        messages.insert(first, {"role": "tool_declare", "content": json.dumps(tools, separators=(",", ":"))})
    return messages


def train_examples(renderer, runs):
    data = []
    source_hashes = {}
    for run in runs:
        summary = json.loads((run / "summary.json").read_text(encoding="utf-8"))
        if summary["split"] != "train" or summary["mode"] != "scripted":
            raise ValueError(f"expected a scripted train run: {run}")
        for app, result in summary["results"].items():
            if not result["passed"] or result.get("failed_calls", 0) or result.get("calls_after_evidence", 0):
                raise ValueError(f"scripted fixture is unsuccessful or made excess calls: {run}/{app}")
            source = (run / app / "model.jsonl").read_bytes()
            source_hashes[f"{run.name}/{app}"] = sha256(source).hexdigest()
            for line in source.decode("utf-8").splitlines():
                turn = json.loads(line)
                if turn["status"] != "ok":
                    raise ValueError(f"non-successful model turn: {run}/{app}")
                target = turn["response"]["choices"][0]["message"]
                rendered, weights = renderer.build_supervised_example(
                    messages_for(turn["request"], target), train_on_what=TrainOnWhat.LAST_ASSISTANT_MESSAGE,
                    effort=EFFORT,
                )
                if rendered.length > CONTEXT or not weights.any():
                    raise ValueError(f"invalid token count or empty target: {run}/{app}")
                data.append(datum_from_model_input_weights(rendered, weights, max_length=CONTEXT))
    return data, source_hashes


class InklingProxy(ModelProxy):
    def __init__(self, renderer, sampler, record_path):
        super().__init__(mode="scripted", model_id=MODEL_ID, record_path=record_path,
                         ceiling_tokens=CONTEXT, default_output_reserve=DEFAULT_MAX_TOKENS,
                         responder=lambda _: {})
        self.renderer = renderer
        self.sampler = sampler
        self.lock = threading.Lock()

    def count_tokens(self, body):
        with self.lock:
            prompt = self.renderer.build_generation_prompt(messages_for(body), effort=EFFORT)
        return prompt.length, "inkling_renderer"

    def _complete(self, body, input_tokens=0):
        with self.lock:
            prompt = self.renderer.build_generation_prompt(messages_for(body), effort=EFFORT)
        cap = min(DEFAULT_MAX_TOKENS, int(body.get("max_tokens") or body.get("max_completion_tokens")
                                         or DEFAULT_MAX_TOKENS))
        task = self.sampler.sample(prompt=prompt, num_samples=1, sampling_params=tinker.SamplingParams(
            max_tokens=cap, temperature=0.0, seed=0, stop=self.renderer.get_stop_sequences(),
        )).result(timeout=240)
        tokens = task.sequences[0].tokens
        with self.lock:
            message, termination = self.renderer.parse_response(tokens)
        output = tinker_messages_to_openai([message])["messages"][0]
        output.pop("reasoning_content", None)
        if not termination.is_clean:
            output.pop("tool_calls", None)
        for call in output.get("tool_calls", []):
            if not call.get("id"):
                call["id"] = "call_" + uuid.uuid4().hex
        finish = "tool_calls" if output.get("tool_calls") else ("stop" if termination.is_clean else "length")
        usage = {"prompt_tokens": input_tokens, "completion_tokens": len(tokens),
                 "total_tokens": input_tokens + len(tokens)}
        return {"id": "chatcmpl-" + uuid.uuid4().hex, "object": "chat.completion", "created": 0, "model": MODEL_ID,
                "choices": [{"index": 0, "message": output, "finish_reason": finish}], "usage": usage}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve")
    serve.add_argument("--checkpoint", help="Tinker sampler checkpoint on the free Inkling model")
    serve.add_argument("--port", type=int, required=True)
    serve.add_argument("--trace", type=Path, required=True)
    check = commands.add_parser("render-check")
    check.add_argument("runs", type=Path, nargs="+")
    train = commands.add_parser("train")
    train.add_argument("runs", type=Path, nargs="+")
    train.add_argument("--out", type=Path, required=True)
    train.add_argument("--steps", type=int, default=4)
    args = parser.parse_args()
    renderer = renderers.get_renderer("tml_v0", tokenizer_utils.get_tokenizer(FREE_MODEL), model_name=FREE_MODEL)
    if args.command != "serve":
        data, source_hashes = train_examples(renderer, args.runs)
        if not data:
            raise ValueError("no supervised turns")
        print(json.dumps({"train_turns": len(data), "max_sequence_tokens": max(row.model_input.length for row in data)}),
              flush=True)
        if args.command == "render-check":
            return
    if not os.environ.get("TINKER_API_KEY"):
        raise RuntimeError("TINKER_API_KEY is required")
    service = tinker.ServiceClient()
    if args.command == "serve":
        sampling = service.create_sampling_client(model_path=args.checkpoint) if args.checkpoint else (
            service.create_sampling_client(base_model=FREE_MODEL))
        sampler = sampling.result()
        if sampler.get_base_model() != FREE_MODEL:
            raise RuntimeError("sampler must use the free Inkling model")
        proxy = InklingProxy(renderer, sampler, args.trace)
        server, url = serve_proxy_http(proxy, port=args.port)
        print(json.dumps({"ready": url, "model": FREE_MODEL, "adapter": bool(args.checkpoint)}), flush=True)
        try:
            threading.Event().wait()
        finally:
            server.shutdown()
            server.server_close()
        return

    if args.out.exists() or args.steps < 1:
        raise ValueError("training requires a fresh output path and a positive step count")
    client = service.create_lora_training_client(base_model=FREE_MODEL, rank=8, seed=0, train_unembed=False).result()
    if client.get_info().model_data.model_name != FREE_MODEL:
        raise RuntimeError("training client must use the free Inkling model")
    rng = random.Random(0)
    remaining = []
    batch_size = min(4, len(data))
    for step in range(1, args.steps + 1):
        if len(remaining) < batch_size:
            remaining.extend(rng.sample(data, len(data)))
        batch, remaining = remaining[:batch_size], remaining[batch_size:]
        gradients = client.forward_backward(batch, loss_fn="cross_entropy")
        update = client.optim_step(tinker.AdamParams(learning_rate=1e-4))
        gradients.result(timeout=900)
        update.result(timeout=900)
        print(json.dumps({"step": step, "batch": len(batch)}), flush=True)
    tag = "gdk-pilot-" + uuid.uuid4().hex[:10]
    checkpoint = client.save_weights_for_sampler(tag).result(timeout=900).path
    with args.out.open("x", encoding="utf-8") as handle:
        json.dump({"model": FREE_MODEL, "steps": args.steps, "sampler_checkpoint": checkpoint,
                   "train_turns": len(data), "effort": EFFORT, "rank": 8, "source_hashes": source_hashes},
                  handle, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    main()
