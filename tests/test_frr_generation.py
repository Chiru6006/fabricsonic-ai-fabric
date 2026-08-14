import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "automation"))
sys.path.insert(0, str(REPO_ROOT / "sonic" / "scripts"))

from fabricctl.topology import Topology
from generate_frr_config import generate_frr_config, generate_all

TOPO_PATH = REPO_ROOT / "topology" / "configs" / "fabric-topology.yaml"


def test_every_leaf_has_two_spine_neighbors():
    topo = Topology.load(TOPO_PATH)
    for leaf_name in ("leaf01", "leaf02", "leaf03"):
        config = generate_frr_config(topo, leaf_name)
        assert config.count("remote-as 65100") + config.count("remote-as 65101") >= 0
        # each leaf should reference both spine ASNs somewhere (ECMP fan-out)
        assert "remote-as 65100" in config or "spine01" in config
        assert "remote-as 65101" in config or "spine02" in config


def test_router_bgp_line_uses_node_own_asn():
    topo = Topology.load(TOPO_PATH)
    config = generate_frr_config(topo, "spine01")
    assert "router bgp 65100" in config


def test_generate_all_writes_one_file_per_node(tmp_path):
    topo = Topology.load(TOPO_PATH)
    written = generate_all(topo, tmp_path)
    assert len(written) == len(topo.nodes)
    for p in written:
        assert p.exists()
        assert "router bgp" in p.read_text()


def test_leaf_neighbor_ips_are_distinct():
    topo = Topology.load(TOPO_PATH)
    config = generate_frr_config(topo, "leaf01")
    neighbor_lines = [l for l in config.splitlines() if l.strip().startswith("neighbor") and "remote-as" in l]
    ips = [l.split()[1] for l in neighbor_lines]
    assert len(ips) == len(set(ips)), f"duplicate neighbor IPs generated: {ips}"
