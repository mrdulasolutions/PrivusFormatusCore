# SPDX-License-Identifier: Apache-2.0
"""Version 1 local policy and metadata projection. No transport or credential access."""
from dataclasses import dataclass
from enum import Enum
import re
from uuid import UUID


class Profile(str, Enum):
    OFFLINE = "offline"
    ISOLATED = "isolated"
    TRANSFER = "transfer"


@dataclass(frozen=True)
class Policy:
    revision: int
    profile: Profile = Profile.OFFLINE
    grants: frozenset[str] = frozenset()

    def __post_init__(self):
        if type(self.revision) is not int or self.revision < 1 or not isinstance(self.profile, Profile):
            raise ValueError("Invalid policy")
        if type(self.grants) is not frozenset or not self.grants <= FIELDS.keys():
            raise ValueError("Invalid metadata grant")
        if self.profile is Profile.OFFLINE and self.grants:
            raise ValueError("Standalone profile has no metadata channel")


FIELDS = {
    "system": r"macos|windows|linux",
    "accelerator": r"metal|cpu|cuda|unknown",
    "app_version": r"[0-9]{1,4}(?:\.[0-9]{1,4}){2}",
    "backend_version": r"[0-9]{1,4}(?:\.[0-9]{1,4}){2}",
    "job_state": r"queued|running|paused|cancelled|failed|completed",
    "assurance": r"unverified|experimental|qualified",
    "model_count": r"0|[1-9][0-9]{0,5}",
}


def project(policy: Policy, device: UUID, values: dict[str, str], *, enrolled=False):
    if policy.profile is Profile.OFFLINE or not policy.grants:
        raise PermissionError("No metadata authorized")
    if policy.profile is Profile.ISOLATED and enrolled is not True:
        raise PermissionError("Enrollment required")
    if not isinstance(device, UUID) or device.version != 4:
        raise ValueError("Use a random tenant-scoped identity")
    if values.keys() - policy.grants:
        raise PermissionError("Scope expansion refused")
    for field, value in values.items():
        if type(value) is not str or not re.fullmatch(FIELDS[field], value):
            raise ValueError("Invalid metadata")
    return dict(schema=1, revision=policy.revision, device=str(device),
                delivery="bundle" if policy.profile is Profile.TRANSFER else "client-pull",
                metadata=dict(values))
