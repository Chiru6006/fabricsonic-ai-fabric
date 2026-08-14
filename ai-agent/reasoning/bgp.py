"""Evidence-grounded BGP root-cause reasoning.

This is deliberately a rules engine, not a free-form LLM call: the project
spec requires the agent to never invent network facts, and a deterministic
engine over structured evidence is the only way to guarantee that. Every
candidate the engine emits cites exactly which evidence fields it used and
whether the field was OBSERVED (present in input) or the conclusion is
INFERRED (derived from one or more OBSERVED fields). Fields not supplied are
UNKNOWN and are never treated as a negative signal.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from agent.evidence import BgpEvidence


class Basis(str, Enum):
    OBSERVED = "OBSERVED"
    INFERRED = "INFERRED"
    UNKNOWN = "UNKNOWN"


@dataclass
class EvidenceItem:
    text: str
    basis: Basis

    def __str__(self) -> str:
        return f"[{self.basis.value}] {self.text}"


@dataclass
class RootCauseCandidate:
    label: str
    likelihood: str  # "high" | "medium" | "low"
    evidence: list[EvidenceItem] = field(default_factory=list)


@dataclass
class DiagnosisReport:
    neighbor_ip: str
    bgp_state: str
    candidates: list[RootCauseCandidate]
    recommended_next_diagnostic: str
    unknowns: list[str]


def diagnose_bgp_idle(ev: BgpEvidence) -> DiagnosisReport:
    if ev.bgp_state not in ("Idle", "Active", "Connect"):
        raise ValueError(
            f"diagnose_bgp_idle called with bgp_state={ev.bgp_state!r}; "
            "this reasoning path is for non-Established sessions only"
        )

    candidates: list[RootCauseCandidate] = []
    unknowns: list[str] = []

    # --- Candidate: physical/interface down ---
    if ev.interface_status is not None:
        if ev.interface_status == "down":
            candidates.append(RootCauseCandidate(
                label="Local interface down",
                likelihood="high",
                evidence=[EvidenceItem(
                    f"interface {ev.local_interface or '(unspecified)'} status = down",
                    Basis.OBSERVED,
                )],
            ))
        else:
            candidates.append(RootCauseCandidate(
                label="Local interface down",
                likelihood="low",
                evidence=[EvidenceItem(
                    f"interface {ev.local_interface or '(unspecified)'} is up", Basis.OBSERVED,
                )],
            ))
    else:
        unknowns.append("local interface status")

    # --- Candidate: TCP/179 connectivity failure ---
    if ev.tcp_179_connect_success is not None:
        if not ev.tcp_179_connect_success:
            likelihood = "high"
            support = [EvidenceItem("TCP/179 connection failed", Basis.OBSERVED)]
            if ev.neighbor_icmp_reachable:
                support.append(EvidenceItem(
                    "neighbor is ICMP-reachable but TCP/179 still fails — points at "
                    "ACL/firewall filtering or the remote BGP process, not an L3 path issue",
                    Basis.INFERRED,
                ))
            candidates.append(RootCauseCandidate(
                "TCP/179 connectivity failure (filtering or remote BGP process down)",
                likelihood, support,
            ))
        else:
            candidates.append(RootCauseCandidate(
                "TCP/179 connectivity failure", "low",
                [EvidenceItem("TCP/179 connection succeeded", Basis.OBSERVED)],
            ))
    else:
        unknowns.append("TCP/179 connect result")

    # --- Candidate: routing/reachability to peer unavailable ---
    if ev.route_to_neighbor_present is not None:
        if not ev.route_to_neighbor_present:
            candidates.append(RootCauseCandidate(
                "Route to peer unavailable", "high",
                [EvidenceItem("no route to neighbor IP in the routing table", Basis.OBSERVED)],
            ))
        else:
            candidates.append(RootCauseCandidate(
                "Route to peer unavailable", "low",
                [EvidenceItem("route to neighbor IP is present", Basis.OBSERVED)],
            ))
    else:
        unknowns.append("route-to-neighbor presence")

    # --- Candidate: ASN / config mismatch ---
    if ev.bgp_config_asn_match is not None:
        if not ev.bgp_config_asn_match:
            candidates.append(RootCauseCandidate(
                "BGP configuration mismatch (ASN)", "medium",
                [EvidenceItem("configured remote-as does not match peer's actual ASN", Basis.OBSERVED)],
            ))
    else:
        unknowns.append("ASN config match")

    # --- Candidate: authentication mismatch ---
    if ev.bgp_auth_configured_both_sides is not None:
        if not ev.bgp_auth_configured_both_sides:
            candidates.append(RootCauseCandidate(
                "Authentication mismatch", "medium",
                [EvidenceItem(
                    "BGP auth (e.g. MD5) not consistently configured on both sides",
                    Basis.OBSERVED,
                )],
            ))
    else:
        unknowns.append("auth configuration match")

    # rank: high > medium > low, keep stable order otherwise
    order = {"high": 0, "medium": 1, "low": 2}
    candidates.sort(key=lambda c: order[c.likelihood])

    top = candidates[0] if candidates else None
    if top and top.likelihood == "high" and "TCP/179" in top.label:
        next_step = (
            "Check TCP/179 filtering (ACLs/firewall) on the path and confirm "
            "the remote BGP process is running."
        )
    elif top and top.likelihood == "high" and "interface" in top.label.lower():
        next_step = (
            f"Bring up / investigate local interface {ev.local_interface or ''} — "
            "check physical layer and errdisable state."
        )
    elif top and top.likelihood == "high" and "Route to peer" in top.label:
        next_step = (
            "Investigate underlay routing to the neighbor's loopback/IP "
            "before troubleshooting BGP itself."
        )
    elif unknowns:
        next_step = f"Collect missing evidence first: {', '.join(unknowns)}."
    else:
        next_step = "No high-likelihood candidate found from available evidence; escalate for manual review."

    return DiagnosisReport(
        neighbor_ip=ev.neighbor_ip,
        bgp_state=ev.bgp_state,
        candidates=candidates,
        recommended_next_diagnostic=next_step,
        unknowns=unknowns,
    )


def format_report(report: DiagnosisReport) -> str:
    lines = [
        f"BGP neighbor {report.neighbor_ip} is {report.bgp_state}.",
        "",
        "Root cause candidates (ranked):",
    ]
    for i, c in enumerate(report.candidates, 1):
        lines.append(f"  {i}. [{c.likelihood.upper()}] {c.label}")
        for e in c.evidence:
            lines.append(f"       {e}")
    if report.unknowns:
        lines.append("")
        lines.append("UNKNOWN (not supplied, not assumed): " + ", ".join(report.unknowns))
    lines.append("")
    lines.append(f"Recommended next diagnostic: {report.recommended_next_diagnostic}")
    return "\n".join(lines)
