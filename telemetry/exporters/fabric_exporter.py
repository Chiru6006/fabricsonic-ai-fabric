"""Exports fabric metrics in Prometheus text exposition format.

HONESTY NOTE: metric *values* below are synthetic samples (no live SONiC
fabric is running in this dev sandbox to poll COUNTERS_DB/STATE_DB from —
see repo root README). The exporter's structure, metric naming, and
exposition-format correctness are real and verified by
tests/test_exporter.py. Wiring this to real data means replacing
`collect_sample_metrics()` with real `redis-cli -n COUNTERS_DB` /
`sonic-db-cli` polling against a running fabric (Phase 6+).

Metric naming follows Prometheus conventions and mirrors what a real
sonic-telemetry-backed exporter would expose.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass
class InterfaceSample:
    node: str
    interface: str
    oper_status_up: int  # 1 or 0 — gauge
    rx_bytes_total: int
    tx_bytes_total: int
    rx_errors_total: int
    rx_drops_total: int


@dataclass
class BgpSessionSample:
    node: str
    neighbor: str
    established: int  # 1 or 0


def collect_sample_metrics() -> tuple[list[InterfaceSample], list[BgpSessionSample]]:
    """Synthetic sample data, clearly not live-collected. See module docstring."""
    interfaces = [
        InterfaceSample("leaf01", "eth1", 1, 10_452_003, 9_881_442, 0, 0),
        InterfaceSample("leaf01", "eth2", 1, 8_221_009, 7_903_112, 2, 0),
        InterfaceSample("leaf02", "eth1", 0, 0, 0, 0, 0),  # simulated down interface
        InterfaceSample("spine01", "eth1", 1, 20_004_552, 19_872_004, 0, 1),
    ]
    bgp_sessions = [
        BgpSessionSample("leaf01", "10.1.1.0", 1),
        BgpSessionSample("leaf01", "10.1.1.6", 1),
        BgpSessionSample("leaf02", "10.1.1.2", 0),  # simulated idle session
    ]
    return interfaces, bgp_sessions


def render_prometheus_text(
    interfaces: Iterable[InterfaceSample], bgp_sessions: Iterable[BgpSessionSample]
) -> str:
    lines = []

    lines.append("# HELP fabricsonic_interface_oper_status Interface operational status (1=up, 0=down)")
    lines.append("# TYPE fabricsonic_interface_oper_status gauge")
    for s in interfaces:
        lines.append(
            f'fabricsonic_interface_oper_status{{node="{s.node}",interface="{s.interface}"}} '
            f"{s.oper_status_up}"
        )

    lines.append("# HELP fabricsonic_interface_rx_bytes_total Received bytes")
    lines.append("# TYPE fabricsonic_interface_rx_bytes_total counter")
    for s in interfaces:
        lines.append(
            f'fabricsonic_interface_rx_bytes_total{{node="{s.node}",interface="{s.interface}"}} '
            f"{s.rx_bytes_total}"
        )

    lines.append("# HELP fabricsonic_interface_tx_bytes_total Transmitted bytes")
    lines.append("# TYPE fabricsonic_interface_tx_bytes_total counter")
    for s in interfaces:
        lines.append(
            f'fabricsonic_interface_tx_bytes_total{{node="{s.node}",interface="{s.interface}"}} '
            f"{s.tx_bytes_total}"
        )

    lines.append("# HELP fabricsonic_interface_rx_errors_total Receive errors")
    lines.append("# TYPE fabricsonic_interface_rx_errors_total counter")
    for s in interfaces:
        lines.append(
            f'fabricsonic_interface_rx_errors_total{{node="{s.node}",interface="{s.interface}"}} '
            f"{s.rx_errors_total}"
        )

    lines.append("# HELP fabricsonic_interface_rx_drops_total Receive drops")
    lines.append("# TYPE fabricsonic_interface_rx_drops_total counter")
    for s in interfaces:
        lines.append(
            f'fabricsonic_interface_rx_drops_total{{node="{s.node}",interface="{s.interface}"}} '
            f"{s.rx_drops_total}"
        )

    lines.append("# HELP fabricsonic_bgp_session_established BGP session established (1=yes, 0=no)")
    lines.append("# TYPE fabricsonic_bgp_session_established gauge")
    for b in bgp_sessions:
        lines.append(
            f'fabricsonic_bgp_session_established{{node="{b.node}",neighbor="{b.neighbor}"}} '
            f"{b.established}"
        )

    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    interfaces, bgp_sessions = collect_sample_metrics()
    print(render_prometheus_text(interfaces, bgp_sessions))
