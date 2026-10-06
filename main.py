"""CLI entry point: python main.py [--mock] [--model M] [--out results.json]"""
import argparse
import json
import os
import sys

import eval_harness
from dataset import build_cases
from llm_client import AnthropicLLMClient, MockLLMClient, DEFAULT_MODEL
from triage import TriageAgent


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mock", action="store_true", help="force MockLLMClient")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--out", default="results.json")
    args = p.parse_args()

    using_mock = args.mock or not os.environ.get("ANTHROPIC_API_KEY")
    if using_mock:
        print("WARNING: using MockLLMClient. Results are mechanical-only, NOT a real "
              "accuracy measurement.", file=sys.stderr)
        client = MockLLMClient()
    else:
        client = AnthropicLLMClient(model=args.model)

    pairs = eval_harness.run(TriageAgent(client), build_cases())
    print(eval_harness.format_report(pairs))

    payload = eval_harness.to_json(pairs)
    payload["backend"] = "mock" if using_mock else args.model
    with open(args.out, "w") as f:
        json.dump(payload, f, indent=2)
    print(f"\nSaved {args.out}")


if __name__ == "__main__":
    main()
