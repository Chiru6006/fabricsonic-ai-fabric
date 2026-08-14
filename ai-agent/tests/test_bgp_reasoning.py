import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.evidence import BgpEvidence
from reasoning.bgp import diagnose_bgp_idle, Basis


def test_spec_example_scenario_tcp_179_blocked():
    """Matches the exact scenario from the project spec:
    interface up, neighbor reachable, TCP/179 fails, BGP stays Idle."""
    ev = BgpEvidence(
        neighbor_ip="10.0.0.2",
        bgp_state="Idle",
        local_interface="eth1",
        interface_status="up",
        neighbor_icmp_reachable=True,
        tcp_179_connect_success=False,
    )
    report = diagnose_bgp_idle(ev)
    top = report.candidates[0]
    assert "TCP/179" in top.label
    assert top.likelihood == "high"
    assert "filtering" in report.recommended_next_diagnostic.lower()


def test_interface_down_outranks_other_candidates():
    ev = BgpEvidence(
        neighbor_ip="10.0.0.2", bgp_state="Idle",
        local_interface="eth1", interface_status="down",
    )
    report = diagnose_bgp_idle(ev)
    assert report.candidates[0].likelihood == "high"
    assert "interface" in report.candidates[0].label.lower()


def test_missing_evidence_is_unknown_not_negative():
    """A field the caller never supplied must show up as UNKNOWN, never as a
    false/negative signal driving a high-likelihood candidate."""
    ev = BgpEvidence(neighbor_ip="10.0.0.2", bgp_state="Idle")
    report = diagnose_bgp_idle(ev)
    assert "local interface status" in report.unknowns
    assert "TCP/179 connect result" in report.unknowns
    # nothing should be "high" likelihood when everything is unknown
    assert all(c.likelihood != "high" for c in report.candidates)


def test_all_healthy_signals_yield_no_high_likelihood_candidate():
    ev = BgpEvidence(
        neighbor_ip="10.0.0.2", bgp_state="Idle",
        local_interface="eth1", interface_status="up",
        neighbor_icmp_reachable=True, tcp_179_connect_success=True,
        route_to_neighbor_present=True, bgp_config_asn_match=True,
        bgp_auth_configured_both_sides=True,
    )
    report = diagnose_bgp_idle(ev)
    assert all(c.likelihood != "high" for c in report.candidates)


def test_evidence_items_are_labeled_observed_or_inferred_never_unlabeled():
    ev = BgpEvidence(
        neighbor_ip="10.0.0.2", bgp_state="Idle",
        interface_status="up", neighbor_icmp_reachable=True,
        tcp_179_connect_success=False,
    )
    report = diagnose_bgp_idle(ev)
    for c in report.candidates:
        for e in c.evidence:
            assert e.basis in (Basis.OBSERVED, Basis.INFERRED)


def test_invalid_state_rejected():
    ev = BgpEvidence(neighbor_ip="10.0.0.2", bgp_state="Established")
    try:
        diagnose_bgp_idle(ev)
        assert False, "expected ValueError for Established state"
    except ValueError:
        pass
