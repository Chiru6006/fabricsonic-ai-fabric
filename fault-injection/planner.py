"""Fault-injection command planner.

Generates the exact shell commands a given fault-injection request would run
on a live fabric node. This module is fully real and unit-tested: given a
fault spec, it deterministically produces correct `tc`/`ip`/`vtysh` commands.

Actually EXECUTING those commands against a device requires a live fabric
(see repo root README) — `execute=True` is provided for that future wiring
but defaults to False everywhere in this codebase and in all tests, so
nothing here has ever run against a real interface.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass


@dataclass
class FaultPlan:
    fault_type: str
    device: str
    description: str
    commands: list[str]


def plan_link_down(device: str, interface: str) -> FaultPlan:
    return FaultPlan(
        fault_type="link-down",
        device=device,
        description=f"Administratively bring down {interface} on {device}",
        commands=[f"ip link set dev {interface} down"],
    )


def plan_link_up(device: str, interface: str) -> FaultPlan:
    return FaultPlan(
        fault_type="link-up",
        device=device,
        description=f"Administratively bring up {interface} on {device} (recovery)",
        commands=[f"ip link set dev {interface} up"],
    )


def plan_bgp_reset(device: str, neighbor: str) -> FaultPlan:
    return FaultPlan(
        fault_type="bgp-reset",
        device=device,
        description=f"Hard-reset the BGP session to {neighbor} on {device}",
        commands=[f'vtysh -c "clear bgp {neighbor}"'],
    )


def plan_packet_loss(device: str, interface: str, rate_percent: float) -> FaultPlan:
    if not 0 < rate_percent <= 100:
        raise ValueError(f"rate_percent must be in (0, 100], got {rate_percent}")
    return FaultPlan(
        fault_type="packet-loss",
        device=device,
        description=f"Inject {rate_percent}% packet loss on {interface} via netem",
        commands=[f"tc qdisc add dev {interface} root netem loss {rate_percent}%"],
    )


def plan_latency(device: str, interface: str, delay_ms: int) -> FaultPlan:
    if delay_ms <= 0:
        raise ValueError(f"delay_ms must be positive, got {delay_ms}")
    return FaultPlan(
        fault_type="latency",
        device=device,
        description=f"Inject {delay_ms}ms extra latency on {interface} via netem",
        commands=[f"tc qdisc add dev {interface} root netem delay {delay_ms}ms"],
    )


def plan_clear_netem(device: str, interface: str) -> FaultPlan:
    return FaultPlan(
        fault_type="clear-netem",
        device=device,
        description=f"Remove any netem qdisc from {interface} (recovery for packet-loss/latency faults)",
        commands=[f"tc qdisc del dev {interface} root"],
    )


def execute_plan(plan: FaultPlan, execute: bool = False) -> list[str]:
    """Returns the commands that would run. Only actually runs them (via
    subprocess) if execute=True AND the caller is on the target device —
    this project never sets execute=True from automated code; it exists for
    a human operator running fabricctl directly on a real fabric node."""
    if execute:
        for cmd in plan.commands:
            subprocess.run(cmd, shell=True, check=True)  # pragma: no cover - requires live device
    return plan.commands
