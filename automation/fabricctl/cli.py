"""fabricctl — command-line entrypoint.

Commands implemented in this pass (real, executable logic, no live fabric required):
    fabricctl validate --topology <path>

Commands stubbed with a clear NotImplementedError + phase reference for later phases:
    fabricctl topology / bgp / routes / vxlan / health / telemetry / fault-inject / report
"""

from __future__ import annotations

import sys

import click

from .topology import Topology, TopologyError
from .validators import run_all


@click.group()
@click.version_option()
def main():
    """fabricctl — FabricSONiC automation & validation CLI."""


@main.command()
@click.option("--topology", "topology_path", required=True, type=click.Path(exists=True),
              help="Path to fabric-topology.yaml")
@click.option("--strict", is_flag=True, default=False,
              help="Exit non-zero on warnings too, not just errors.")
def validate(topology_path: str, strict: bool):
    """Validate a fabric topology definition (ASNs, loopbacks, ECMP fan-out, VXLAN)."""
    try:
        topo = Topology.load(topology_path)
    except TopologyError as e:
        click.echo(f"[ERROR] failed to load topology: {e}", err=True)
        sys.exit(2)

    issues = run_all(topo)
    errors = [i for i in issues if i.severity == "error"]
    warnings = [i for i in issues if i.severity == "warning"]

    click.echo(f"Fabric: {topo.fabric_name}  ({len(topo.nodes)} nodes, {len(topo.links)} links)")
    if not issues:
        click.echo("OK — no issues found.")
        sys.exit(0)

    for issue in issues:
        click.echo(str(issue))

    click.echo(f"\n{len(errors)} error(s), {len(warnings)} warning(s)")

    if errors or (strict and warnings):
        sys.exit(1)
    sys.exit(0)


@main.command()
def topology():
    """(Phase 5+) Discover/print live device topology from a running fabric."""
    raise NotImplementedError("Live device discovery requires a running fabric — Phase 5.")


@main.command()
def bgp():
    """(Phase 5+) Validate live BGP session state against topology/configs/fabric-topology.yaml."""
    raise NotImplementedError("Live BGP validation requires a running fabric — Phase 5.")


@main.command()
def health():
    """(Phase 5+) Run the full health-check suite against a live fabric."""
    raise NotImplementedError("Live health checks require a running fabric — Phase 5.")


if __name__ == "__main__":
    main()
