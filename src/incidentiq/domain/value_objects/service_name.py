from __future__ import annotations

import re
from dataclasses import dataclass

from incidentiq.domain.exceptions import InvalidServiceNameError

_SERVICE_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")


@dataclass(frozen=True, slots=True)
class ServiceName:
    value: str

    def __post_init__(self) -> None:
        if not _SERVICE_NAME_PATTERN.fullmatch(self.value):
            raise InvalidServiceNameError(
                f"Invalid service name: {self.value!r} "
                "(expected lowercase kebab-case, e.g. 'order-service')"
            )

    def __str__(self) -> str:
        return self.value
