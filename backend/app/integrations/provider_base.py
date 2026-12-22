from dataclasses import dataclass, field
from typing import List, Dict, Any


@dataclass
class SyncChange:
    entity_type: str
    action: str  # create/update/archive
    external_id: str
    payload: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SyncResult:
    success: bool
    changes: List[SyncChange] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    message: str = ""


class DataProviderAdapter:
    """Interface for authorized data providers.

    Implementations must use documented/authorized APIs only and respect
    authentication, rate limits, and terms. Do not bypass protections.
    """

    name: str = "base"

    def fetch_changes(self) -> SyncResult:
        raise NotImplementedError("Provider adapter not implemented")

    def health_check(self) -> dict:
        return {"ok": False, "message": "No provider adapter configured"}
