"""CLI: python main.py [--backend auto|anthropic|gemini|mock] [--model M]
                      [--repeats N] [--sleep S] [--out results.json]"""
import argparse
import json
import os
import sys

import eval_harness
from dataset import build_cases
from triage import TriageAgent


def pick_backend(name):
    if name == "auto":
        if os.environ.get("ANTHROPIC_API_KEY"):
            return "anthropic"
        if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
            return "gemini"
        return "mock"
    return name


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", default="auto",
                   choices=["auto", "anthropic", "gemini", "mock"])
    p.add_argument("--model", default=None)
    p.add_argument("--repeats", type=int, default=1, help="runs per case")
    p.add_argument("--sleep", type=float, default=0.0, help="seconds between calls")
    p.add_argument("--out", default="results.json")
    args = p.parse_args()

    backend = pick_backend(args.backend)
    if backend == "mock":
        from llm_client import MockLLMClient
        print("WARNING: using MockLLMClient. Results are mechanical-only, NOT a real "
              "accuracy measurement.", file=sys.stderr)
        client, label = MockLLMClient(), "mock"
    elif backend == "gemini":
        from llm_client import GeminiLLMClient, DEFAULT_GEMINI_MODEL
        label = args.model or DEFAULT_GEMINI_MODEL
        client = GeminiLLMClient(model=label)
    else:
        from llm_client import AnthropicLLMClient, DEFAULT_MODEL
        label = args.model or DEFAULT_MODEL
        client = AnthropicLLMClient(model=label)

    pairs = eval_harness.run(TriageAgent(client), build_cases(),
                             repeats=args.repeats, sleep=args.sleep)
    print(eval_harness.format_report(pairs))

    payload = eval_harness.to_json(pairs)
    payload["backend"] = f"{backend}:{label}"
    payload["repeats"] = args.repeats
    with open(args.out, "w") as f:
        json.dump(payload, f, indent=2)
    print(f"\nSaved {args.out}")


if __name__ == "__main__":
    main()
