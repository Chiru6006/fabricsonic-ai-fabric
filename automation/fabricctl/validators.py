"""Real, unit-testable validation logic for a fabric topology.

These validators run against topology/configs/fabric-topology.yaml and do not
require a live fabric — they catch design-time errors (duplicate ASNs,
insufficient ECMP fan-out, dangling links, etc.) before anything is deployed.
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass

from .topology import Topology


@dataclass
class ValidationIssue:
    severity: str  # "error" | "warning"
    check: str
    message: str

    def __str__(self) -> str:
        return f"[{self.severity.upper()}] {self.check}: {self.message}"


def validate_unique_asns(topo: Topology) -> list[ValidationIssue]:
    """Each node should have a distinct ASN (this fabric uses per-node eBGP)."""
    issues = []
    seen: dict[int, str] = {}
    for name, node in topo.nodes.items():
        if node.asn in seen:
            issues.append(ValidationIssue(
                "error", "unique_asns",
                f"ASN {node.asn} used by both '{seen[node.asn]}' and '{name}'",
            ))
        else:
            seen[node.asn] = name
    return issues


def validate_unique_loopbacks(topo: Topology) -> list[ValidationIssue]:
    issues = []
    seen: dict[str, str] = {}
    for name, node in topo.nodes.items():
        try:
            addr = str(ipaddress.ip_interface(node.loopback))
        except ValueError:
            issues.append(ValidationIssue(
                "error", "unique_loopbacks", f"node '{name}' has invalid loopback '{node.loopback}'",
            ))
            continue
        if addr in seen:
            issues.append(ValidationIssue(
                "error", "unique_loopbacks",
                f"loopback {addr} reused by '{seen[addr]}' and '{name}'",
            ))
        else:
            seen[addr] = name
    return issues


def validate_links_reference_known_nodes(topo: Topology) -> list[ValidationIssue]:
    issues = []
    for link in topo.links:
        for endpoint in (link.a, link.b):
            if endpoint not in topo.nodes:
                issues.append(ValidationIssue(
                    "error", "link_endpoints",
                    f"link references unknown node '{endpoint}'",
                ))
    return issues


def validate_link_subnets(topo: Topology) -> list[ValidationIssue]:
    """Point-to-point links should use /31s (or /30) and not overlap."""
    issues = []
    seen_networks = []
    for link in topo.links:
        try:
            net = ipaddress.ip_network(link.subnet, strict=False)
        except ValueError:
            issues.append(ValidationIssue(
                "error", "link_subnets", f"link {link.a}-{link.b} has invalid subnet '{link.subnet}'",
            ))
            continue
        if net.prefixlen not in (31, 30):
            issues.append(ValidationIssue(
                "warning", "link_subnets",
                f"link {link.a}-{link.b} uses /{net.prefixlen}; /31 is conventional for P2P fabric links",
            ))
        for existing in seen_networks:
            if net.overlaps(existing):
                issues.append(ValidationIssue(
                    "error", "link_subnets",
                    f"link {link.a}-{link.b} subnet {net} overlaps with an earlier link subnet {existing}",
                ))
        seen_networks.append(net)
    return issues


def validate_ecmp_fanout(topo: Topology, min_spine_paths: int = 2) -> list[ValidationIssue]:
    """Every leaf should reach at least `min_spine_paths` distinct spines (ECMP)."""
    issues = []
    spines = {n for n, node in topo.nodes.items() if node.role == "spine"}
    leaves = {n for n, node in topo.nodes.items() if node.role == "leaf"}

    for leaf in leaves:
        connected_spines = {n for n in topo.neighbors_of(leaf) if n in spines}
        if len(connected_spines) < min_spine_paths:
            issues.append(ValidationIssue(
                "error", "ecmp_fanout",
                f"leaf '{leaf}' only reaches {len(connected_spines)} spine(s) "
                f"({sorted(connected_spines)}); need >= {min_spine_paths} for ECMP",
            ))
    return issues


def validate_vxlan_segments(topo: Topology) -> list[ValidationIssue]:
    issues = []
    seen_vnis: dict[int, str] = {}
    for seg in topo.vxlan_segments:
        if seg.vni in seen_vnis:
            issues.append(ValidationIssue(
                "error", "vxlan_segments",
                f"VNI {seg.vni} reused by '{seen_vnis[seg.vni]}' and '{seg.name}'",
            ))
        else:
            seen_vnis[seg.vni] = seg.name

        for leaf in seg.leafs:
            if leaf not in topo.nodes:
                issues.append(ValidationIssue(
                    "error", "vxlan_segments",
                    f"segment '{seg.name}' references unknown leaf '{leaf}'",
                ))
            elif topo.nodes[leaf].role != "leaf":
                issues.append(ValidationIssue(
                    "error", "vxlan_segments",
                    f"segment '{seg.name}' references '{leaf}' which is not a leaf",
                ))
            elif topo.nodes[leaf].vtep is None:
                issues.append(ValidationIssue(
                    "warning", "vxlan_segments",
                    f"leaf '{leaf}' used in VXLAN segment '{seg.name}' has no VTEP address configured",
                ))
    return issues


ALL_VALIDATORS = [
    validate_unique_asns,
    validate_unique_loopbacks,
    validate_links_reference_known_nodes,
    validate_link_subnets,
    validate_ecmp_fanout,
    validate_vxlan_segments,
]


def run_all(topo: Topology) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for validator in ALL_VALIDATORS:
        issues.extend(validator(topo))
    return issues
