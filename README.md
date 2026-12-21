# Privus Formatus Core

Intelligence, formed in private.

Portable Python 3.11+ Community package. Runtime uses the standard library. No MLX, CUDA, server dependency, model, telemetry or network client. Building a wheel requires a separately reviewed setuptools build environment. Source tests work offline from this directory with `python3 -B -m unittest discover -s tests -v`.

API 1 defines read-only connectors and local training and inference boundaries in formatus_core/backend.py. The first implementation is a paired assurance runner in assurance.py. A runtime opens one model at a time. A trusted local task supplies its deterministic grader and approved reference retriever. Freeze scenario families before generating examples. The runner rejects family overlap and duplicate questions. Callers must also exclude training leakage and near duplicates.

Diagnostic success on missing evidence takes priority over accuracy, then simpler routes win ties. The explicit training policy filters out both untrained routes. All four arms receive identical held-out cases. The runner reports regressions against the corresponding baseline, requires all missing cases, and permits at most one error in the 16-case extraction profile. If the preselected route fails, return no recommendation. Never use the same holdout to pick a replacement. A recommendation does not authorize deployment.

Current scope excludes the production Mac pipeline, package manager, networking, durable orchestration and third-party adapters. Those remain staged for incremental parity work. See [protocol](docs/protocol.md).
