"""Data classes and the 5-way BugLocation enum."""
from dataclasses import dataclass, field, asdict
from enum import Enum


class BugLocation(str, Enum):
    INSTRUCTIONS = "INSTRUCTIONS"                  # the spec/instructions given to the coder were wrong
    PREVIOUS_SUBFUNCTION = "PREVIOUS_SUBFUNCTION"  # bug in an earlier, already-accepted module
    CURRENT_SUBFUNCTION = "CURRENT_SUBFUNCTION"    # RTL bug in the code just generated
    ASSERTION = "ASSERTION"                        # the SVA itself is wrong
    UNCLEAR = "UNCLEAR"                            # can't tell -> escalate to a human


@dataclass
class InjectedCase:
    case_id: str
    design_name: str
    rtl_correct: str
    rtl_under_test: str          # == rtl_correct when the bug is on the assertion side
    assertion_correct: str
    assertion_under_test: str    # == assertion_correct when the bug is on the RTL side
    counterexample_summary: str  # templated stand-in for a real FPV trace
    ground_truth: BugLocation
    spec_excerpt: str = ""      # the spec sentence(s) the design/assertion should follow

    def to_dict(self):
        d = asdict(self)
        d["ground_truth"] = self.ground_truth.value
        return d


@dataclass
class TriageResult:
    predicted_location: BugLocation
    confidence: float            # 0-1, self-reported
    observation: str = ""
    attempts: list = field(default_factory=list)
    question: str = ""

    def to_dict(self):
        d = asdict(self)
        d["predicted_location"] = self.predicted_location.value
        return d
