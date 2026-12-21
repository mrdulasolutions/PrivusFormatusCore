# SPDX-License-Identifier: Apache-2.0
from dataclasses import dataclass
from typing import ContextManager, Protocol, Callable


@dataclass(frozen=True)
class Capabilities:
    name: str
    accelerator: str
    available_bytes: int
    local_inference: bool
    local_training: bool
    adapter_reload: bool


class TrainingBackend(Protocol):
    """Opaque references must be resolved and authorized by the local adapter."""

    def discover(self) -> Capabilities: ...
    def train(self, dataset_id: str, *, step_limit: int, check: Callable[[], None]) -> str: ...
    def open_model(self, *, trained: bool) -> ContextManager[Callable[[str], str]]: ...


class Connector(Protocol):
    """Read-only discovery. No general tool execution or credential parameter."""

    def snapshot(self, source_id: str) -> str: ...
    def page(self, snapshot_id: str, cursor: str | None) -> tuple[list[str], str | None]: ...
    def fetch(self, snapshot_id: str, item_id: str) -> bytes: ...
