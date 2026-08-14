import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "automation"))

from fabricctl.topology import Topology
from fabricctl import validators

REAL_TOPOLOGY = REPO_ROOT / "topology" / "configs" / "fabric-topology.yaml"


def test_shipped_topology_loads():
    topo = Topology.load(REAL_TOPOLOGY)
    assert topo.fabric_name == "fabricsonic-dev"
    assert len(topo.nodes) == 5
    assert len(topo.links) == 6


def test_shipped_topology_has_no_errors():
    topo = Topology.load(REAL_TOPOLOGY)
    issues = validators.run_all(topo)
    errors = [i for i in issues if i.severity == "error"]
    assert errors == [], f"unexpected errors in shipped topology: {errors}"


def test_duplicate_asn_detected():
    topo = Topology.load(REAL_TOPOLOGY)
    topo.nodes["leaf02"].asn = topo.nodes["leaf01"].asn  # inject a duplicate
    issues = validators.validate_unique_asns(topo)
    assert any(i.check == "unique_asns" for i in issues)


def test_duplicate_loopback_detected():
    topo = Topology.load(REAL_TOPOLOGY)
    topo.nodes["leaf02"].loopback = topo.nodes["leaf01"].loopback
    issues = validators.validate_unique_loopbacks(topo)
    assert any(i.check == "unique_loopbacks" for i in issues)


def test_dangling_link_detected():
    topo = Topology.load(REAL_TOPOLOGY)
    topo.links[0].b = "nonexistent-node"
    issues = validators.validate_links_reference_known_nodes(topo)
    assert any(i.check == "link_endpoints" for i in issues)


def test_overlapping_subnets_detected():
    topo = Topology.load(REAL_TOPOLOGY)
    topo.links[1].subnet = topo.links[0].subnet  # force overlap
    issues = validators.validate_link_subnets(topo)
    assert any(i.check == "link_subnets" and i.severity == "error" for i in issues)


def test_insufficient_ecmp_fanout_detected():
    topo = Topology.load(REAL_TOPOLOGY)
    # Remove leaf03's link to spine02, leaving it single-homed to spine
    topo.links = [l for l in topo.links if not (l.a == "spine02" and l.b == "leaf03")]
    issues = validators.validate_ecmp_fanout(topo, min_spine_paths=2)
    assert any(i.check == "ecmp_fanout" and "leaf03" in i.message for i in issues)


def test_vxlan_segment_referencing_unknown_leaf_detected():
    topo = Topology.load(REAL_TOPOLOGY)
    topo.vxlan_segments[0].leafs.append("leaf99")
    issues = validators.validate_vxlan_segments(topo)
    assert any(i.check == "vxlan_segments" and "leaf99" in i.message for i in issues)


def test_vxlan_segment_pointing_at_spine_flagged():
    topo = Topology.load(REAL_TOPOLOGY)
    topo.vxlan_segments[0].leafs.append("spine01")
    issues = validators.validate_vxlan_segments(topo)
    assert any(i.check == "vxlan_segments" and "not a leaf" in i.message for i in issues)


def test_duplicate_vni_detected():
    topo = Topology.load(REAL_TOPOLOGY)
    topo.vxlan_segments[1].vni = topo.vxlan_segments[0].vni
    issues = validators.validate_vxlan_segments(topo)
    assert any(i.check == "vxlan_segments" and "reused" in i.message for i in issues)
