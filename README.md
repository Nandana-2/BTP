# Spec2Verified — Phase 1: Stage-6 Triage Prototype

Classifies a failing FPV run as RTL bug / assertion bug / unclear, with a confidence
and an Observation/Attempts/Question bundle, then calibrates it on injected-bug cases.

## Quickstart
    python main.py                      # mock client (no key) — harness smoke test only
    pip install anthropic
    export ANTHROPIC_API_KEY=sk-...
    python main.py                      # real Claude client
    python main.py --model <model-id>   # or set SPEC2V_MODEL

Output: per-case results, confusion matrix, threshold sweep -> stdout and results.json.

## Caveats
- Mock accuracy is meaningless. Counterexamples are templated, not real JasperGold traces.
- 3 toy cases = smoke test. Calibration needs 30-50+ real labeled cases (Build Plan §11).
- Add new cases in dataset.py: one flaw, one side, record ground truth.
