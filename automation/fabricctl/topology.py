"""Topology loading and typed access for fabric-topology.yaml."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml


class TopologyError(ValueError):
    """Raised when a topology file is structurally invalid."""


@dataclass
class Node:
    name: str
    role: str
    asn: int
    loopback: str
    vtep: Optional[str] = None


@dataclass
class Link:
    a: str
    a_if: str
    b: str
    b_if: str
    subnet: str


@dataclass
class VxlanSegment:
    vni: int
    name: str
    leafs: list[str] = field(default_factory=list)


@dataclass
class Topology:
    fabric_name: str
    nodes: dict[str, Node]
    links: list[Link]
    vxlan_segments: list[VxlanSegment]

    @classmethod
    def load(cls, path: str | Path) -> "Topology":
        path = Path(path)
        if not path.exists():
            raise TopologyError(f"topology file not found: {path}")

        with open(path) as f:
            raw = yaml.safe_load(f)

        if not raw or "nodes" not in raw:
            raise TopologyError("topology file missing required 'nodes' section")

        nodes = {}
        for name, attrs in raw["nodes"].items():
            try:
                nodes[name] = Node(name=name, **attrs)
            except TypeError as e:
                raise TopologyError(f"node '{name}' has invalid/missing fields: {e}") from e

        links = [Link(**link_attrs) for link_attrs in raw.get("links", [])]
        vxlan = [VxlanSegment(**v) for v in raw.get("vxlan_segments", [])]

        return cls(
            fabric_name=raw.get("fabric_name", "unnamed-fabric"),
            nodes=nodes,
            links=links,
            vxlan_segments=vxlan,
        )

    def neighbors_of(self, node_name: str) -> list[str]:
        result = []
        for link in self.links:
            if link.a == node_name:
                result.append(link.b)
            elif link.b == node_name:
                result.append(link.a)
        return result
