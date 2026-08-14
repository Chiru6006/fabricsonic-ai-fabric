"""Evidence schema for the AI troubleshooting agent.

Design principle (per project spec): the agent must never invent facts. Every
field here is Optional — a field left as None means "unknown," not "false."
The reasoning engine (reasoning/bgp.py) must treat None as UNKNOWN, not as a
negative signal, and must label every claim it makes as OBSERVED (present in
this evidence object) or INFERRED (derived by a rule from OBSERVED evidence).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class BgpEvidence:
    neighbor_ip: str
    bgp_state: str  # e.g. "Idle", "Active", "Established"

    local_interface: Optional[str] = None
    interface_status: Optional[str] = None  # "up" | "down" | None (unknown)
    neighbor_icmp_reachable: Optional[bool] = None
    tcp_179_connect_success: Optional[bool] = None
    bgp_config_asn_match: Optional[bool] = None
    bgp_auth_configured_both_sides: Optional[bool] = None
    route_to_neighbor_present: Optional[bool] = None

    def observed_fields(self) -> dict:
        """Only the fields that were actually supplied (not None)."""
        result = {}
        for field_name in (
            "local_interface", "interface_status", "neighbor_icmp_reachable",
            "tcp_179_connect_success", "bgp_config_asn_match",
            "bgp_auth_configured_both_sides", "route_to_neighbor_present",
        ):
            value = getattr(self, field_name)
            if value is not None:
                result[field_name] = value
        return result
