import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fault-injection"))

import pytest
from planner import (
    plan_link_down, plan_bgp_reset, plan_packet_loss, plan_latency,
    plan_clear_netem, execute_plan,
)


def test_link_down_generates_correct_ip_command():
    plan = plan_link_down("leaf01", "eth2")
    assert plan.commands == ["ip link set dev eth2 down"]


def test_bgp_reset_generates_correct_vtysh_command():
    plan = plan_bgp_reset("spine01", "10.0.0.2")
    assert 'clear bgp 10.0.0.2' in plan.commands[0]


def test_packet_loss_rejects_invalid_rate():
    with pytest.raises(ValueError):
        plan_packet_loss("leaf01", "eth3", 0)
    with pytest.raises(ValueError):
        plan_packet_loss("leaf01", "eth3", 150)


def test_packet_loss_generates_correct_netem_command():
    plan = plan_packet_loss("leaf01", "eth3", 5)
    assert plan.commands == ["tc qdisc add dev eth3 root netem loss 5%"]


def test_latency_rejects_non_positive_delay():
    with pytest.raises(ValueError):
        plan_latency("leaf01", "eth4", 0)


def test_latency_generates_correct_netem_command():
    plan = plan_latency("leaf01", "eth4", 20)
    assert plan.commands == ["tc qdisc add dev eth4 root netem delay 20ms"]


def test_clear_netem_generates_correct_command():
    plan = plan_clear_netem("leaf01", "eth3")
    assert plan.commands == ["tc qdisc del dev eth3 root"]


def test_execute_plan_default_never_executes_only_returns_commands():
    plan = plan_link_down("leaf01", "eth2")
    result = execute_plan(plan)  # execute defaults to False
    assert result == plan.commands
