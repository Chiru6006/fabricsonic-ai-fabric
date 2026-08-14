import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "telemetry" / "exporters"))

from fabric_exporter import collect_sample_metrics, render_prometheus_text

METRIC_LINE_RE = re.compile(r'^[a-zA-Z_:][a-zA-Z0-9_:]*(\{[^}]*\})?\s+-?[0-9.]+$')


def test_output_is_well_formed_prometheus_text():
    interfaces, bgp = collect_sample_metrics()
    text = render_prometheus_text(interfaces, bgp)
    for line in text.strip().splitlines():
        if line.startswith("#"):
            assert line.startswith("# HELP") or line.startswith("# TYPE")
            continue
        assert METRIC_LINE_RE.match(line), f"malformed metric line: {line!r}"


def test_every_help_line_has_a_matching_type_line():
    interfaces, bgp = collect_sample_metrics()
    text = render_prometheus_text(interfaces, bgp)
    lines = text.strip().splitlines()
    metric_names_with_help = set()
    metric_names_with_type = set()
    for line in lines:
        if line.startswith("# HELP"):
            metric_names_with_help.add(line.split()[2])
        elif line.startswith("# TYPE"):
            metric_names_with_type.add(line.split()[2])
    assert metric_names_with_help == metric_names_with_type


def test_down_interface_reflected_as_zero():
    interfaces, bgp = collect_sample_metrics()
    text = render_prometheus_text(interfaces, bgp)
    assert 'fabricsonic_interface_oper_status{node="leaf02",interface="eth1"} 0' in text
