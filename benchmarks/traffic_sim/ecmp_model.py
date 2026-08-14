"""ECMP flow-to-path hashing and load-distribution modeling.

HONESTY NOTE: this models the *algorithmic behavior* of ECMP hashing and
resulting link-load distribution for synthetic GPU-to-GPU flows — it is a
real, computed simulation, not a lookup of hardware-measured numbers. It
does not model actual Spectrum ASIC hash function internals (those are
vendor-specific and undocumented); it uses a standard 5-tuple CRC-style hash
as a stand-in, which is architecturally representative of how ECMP hashing
works in general (documented, publicly-known technique), not a claim about
any specific vendor's implementation.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass


@dataclass(frozen=True)
class Flow:
    src: str
    dst: str
    sport: int
    dport: int
    size_bytes: int


def ecmp_hash(flow: Flow, num_paths: int) -> int:
    """Deterministic 5-tuple hash -> path index, mirroring standard ECMP
    behavior (same 5-tuple always takes the same path; different flows
    scatter across paths)."""
    key = f"{flow.src}:{flow.sport}->{flow.dst}:{flow.dport}".encode()
    return zlib.crc32(key) % num_paths


def distribute_flows(flows: list[Flow], num_paths: int) -> dict[int, int]:
    """Returns {path_index: total_bytes_assigned}."""
    loads = {i: 0 for i in range(num_paths)}
    for flow in flows:
        path = ecmp_hash(flow, num_paths)
        loads[path] += flow.size_bytes
    return loads


def imbalance_ratio(loads: dict[int, int]) -> float:
    """max/mean load ratio — 1.0 is perfectly balanced, higher means worse
    ECMP polarization. This is a standard way to quantify hash-based
    load-balancing skew."""
    values = list(loads.values())
    mean = sum(values) / len(values) if values else 0
    if mean == 0:
        return 1.0
    return max(values) / mean


def gpu_allreduce_flows(gpu_nodes: list[str], flow_size_bytes: int) -> list[Flow]:
    """Models a ring-allreduce-style traffic pattern: every GPU sends to
    every other GPU once (a simplified stand-in for real collective
    communication scheduling, which is far more structured — this is
    intentionally the simple/conservative case, not a claim of matching
    real NCCL ring-allreduce scheduling)."""
    flows = []
    for i, src in enumerate(gpu_nodes):
        for j, dst in enumerate(gpu_nodes):
            if i == j:
                continue
            flows.append(Flow(
                src=src, dst=dst, sport=50000 + i, dport=50000 + j,
                size_bytes=flow_size_bytes,
            ))
    return flows
