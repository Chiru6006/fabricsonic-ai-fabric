"""Runnable demo of the AI troubleshooting agent against a canned evidence sample.

NOTE: this evidence is a hand-written fixture for demonstration, not collected
from a live fabric (this dev sandbox has no live SONiC devices to poll — see
repo root README). The collectors/ module documents how this would be
populated from real `show bgp summary` / interface / syslog output on a live
fabric in Phase 5+.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent.evidence import BgpEvidence
from reasoning.bgp import diagnose_bgp_idle, format_report

if __name__ == "__main__":
    evidence = BgpEvidence(
        neighbor_ip="10.0.0.2",
        bgp_state="Idle",
        local_interface="eth1",
        interface_status="up",
        neighbor_icmp_reachable=True,
        tcp_179_connect_success=False,
    )
    report = diagnose_bgp_idle(evidence)
    print(format_report(report))
