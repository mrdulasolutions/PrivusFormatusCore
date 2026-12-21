# SPDX-License-Identifier: Apache-2.0
"""Run paired comparisons. Choose with diagnostics and gate once on the holdout."""
from dataclasses import dataclass
from time import monotonic
from typing import Callable, ContextManager, Protocol


@dataclass(frozen=True)
class Case:
    family: str
    question: str
    expected: dict
    abstain: bool = False


class Runtime(Protocol):
    def open_model(self, *, trained: bool) -> ContextManager[Callable[[str], str]]: ...


def compare(runtime: Runtime, diagnostics: list[Case], heldout: list[Case], *,
            retrieve: Callable[[str], str], grade: Callable[[str, dict], bool],
            require_weights: bool, max_errors: int = 1, check=lambda: None):
    """The order-extraction profile. No prompts, labels or responses in the report."""
    if (not diagnostics or len(heldout) < 16 or type(max_errors) is not int
            or not 0 <= max_errors < len(heldout) or type(require_weights) is not bool):
        raise ValueError("Invalid suite or policy")
    if {x.family for x in diagnostics} & {x.family for x in heldout}:
        raise ValueError("Scenario overlap")
    all_cases = diagnostics + heldout
    if len({c.question.strip().casefold() for c in all_cases}) != len(all_cases):
        raise ValueError("Duplicate question")
    for suite in (diagnostics, heldout):
        if not 0 < sum(c.abstain for c in suite) < len(suite):
            raise ValueError("Include both complete and insufficient examples")

    def run(cases):
        # Retrieve once so the paired base and adapter always see identical evidence.
        evidence = [retrieve(c.question) for c in cases]
        if any(not isinstance(e, str) or not e.strip() or len(e) > 2048 for e in evidence):
            raise ValueError("Missing or oversized retrieval evidence")
        scores = {}
        for trained, label in ((False, "base"), (True, "tuned")):
            check()
            with runtime.open_model(trained=trained) as predict:
                for rag in (False, True):
                    results = []
                    start = monotonic()
                    for case, context in zip(cases, evidence, strict=True):
                        check()
                        prompt = case.question
                        if rag:
                            prompt = f"Reference only: {context}\nOrder: {prompt}"
                        results.append(grade(predict(prompt), case.expected) is True)
                    scores[label + ("_rag" if rag else "")] = {
                        "passed": sum(results), "total": len(results),
                        "missing_errors": sum(c.abstain and not ok for c, ok in zip(cases, results)),
                        "seconds": round(monotonic()-start, 4), "outcomes": results,
                    }
                del predict
        return scores

    diagnostic = run(diagnostics)
    eligible = [name for name in diagnostic if not require_weights or name.startswith("tuned")]
    # Stable ties prefer the simpler route. Never rerank using acceptance outcomes.
    winner = max(eligible, key=lambda k: (diagnostic[k]["missing_errors"] == 0,
                                          diagnostic[k]["passed"], not k.endswith("_rag"),
                                          k.startswith("base")))
    scores = run(heldout)
    for name, score in scores.items():
        baseline = scores["base_rag" if name.endswith("_rag") else "base"]
        regressions = sum(b and not c for b, c in zip(baseline["outcomes"], score["outcomes"], strict=True))
        score["regressions"] = regressions
        score["passed_gate"] = (score["passed"] >= score["total"] - max_errors
                                and not score["missing_errors"] and not regressions)
    return dict(schema=1, selected_on_diagnostics=winner, diagnostics=diagnostic, heldout=scores,
                recommendation=winner if scores[winner]["passed_gate"] else None,
                publication_authorized=False)
