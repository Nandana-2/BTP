"""TriageAgent: prompt construction + robust response parsing."""
import json
import re
from llm_client import LLMClient
from models import BugLocation, InjectedCase, TriageResult

SYSTEM_PROMPT = """You are a formal-verification triage agent. A SystemVerilog assertion \
failed in a formal run. Decide where the fault most likely is. Do NOT assume the RTL is \
correct, and do NOT assume the assertion is correct.

Categories (choose exactly one):
- INSTRUCTIONS: the spec/instructions the RTL was written from were wrong or inconsistent.
- PREVIOUS_SUBFUNCTION: a bug in an earlier, already-accepted module feeding this one.
- CURRENT_SUBFUNCTION: an RTL bug in the code just generated.
- ASSERTION: the assertion itself is wrong (operator, timing, expected value, wrong signal).
- UNCLEAR: evidence supports more than one explanation; a human should decide.

Use the specification excerpt (if given) to decide which side matches the intended behavior. If the spec does not settle which side is right, that is UNCLEAR, not a guess.\n\nReport an honest confidence in [0,1]. Prefer UNCLEAR with a precise question over a \
confident guess. Always fill observation, attempts and question: if confidence < 0.9, \
the Observation / Attempts / Question bundle must give a human a specific starting point \
(what you noticed, which explanations you tried, what exactly you'd ask).

Respond with ONLY a JSON object, no prose, no code fences:
{"predicted_location": "<CATEGORY>", "confidence": <float>, "observation": "<str>", \
"attempts": ["<str>", ...], "question": "<str>"}"""


def build_user_prompt(case: InjectedCase) -> str:
    spec = case.spec_excerpt or "(none provided)"
    return (f"Design: {case.design_name}\n\n"
            f"--- Specification excerpt ---\n{spec}\n\n"
            f"--- RTL under test ---\n{case.rtl_under_test}\n\n"
            f"--- Assertion under test ---\n{case.assertion_under_test}\n\n"
            f"--- Counterexample summary ---\n{case.counterexample_summary}\n")


def parse_response(raw: str) -> TriageResult:
    """Tolerant parser. Anything unparseable becomes UNCLEAR @ 0.0 so it escalates."""
    try:
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        data = json.loads(m.group(0))
        loc = BugLocation(str(data["predicted_location"]).strip().upper())
        conf = max(0.0, min(1.0, float(data.get("confidence", 0.0))))
        attempts = data.get("attempts") or []
        if isinstance(attempts, str):
            attempts = [attempts]
        return TriageResult(loc, conf, str(data.get("observation", "")),
                            [str(a) for a in attempts], str(data.get("question", "")))
    except Exception as e:  # noqa: BLE001
        return TriageResult(BugLocation.UNCLEAR, 0.0,
                            f"PARSE_FAILURE: {e}", [raw[:300]], "Model output was not valid JSON.")


class TriageAgent:
    def __init__(self, client: LLMClient):
        self.client = client

    def triage(self, case: InjectedCase) -> TriageResult:
        return parse_response(self.client.complete(SYSTEM_PROMPT, build_user_prompt(case)))
