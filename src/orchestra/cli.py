from typing import Annotated
import typer
import sys
import re
from orchestra.validators.validate_ports import validate_ports, validate_input
from orchestra.validators.validate_tools import validate_tool
from orchestra.validators.validate_target import validate_target
from orchestra.core import runner_tool



app = typer.Typer(chain=True)

@app.command()
def nmap(
    target: Annotated[str, typer.Argument(help="Nmap target you want to scan (IP, Domain, CIDR) 'example.com")],
    ports: Annotated[str | None, typer.Option("--ports", "-p", callback=validate_ports, help="Ports to scan 22 22,80 1-1000 22,80,100-1000")] = None,
    fast: Annotated[bool, typer.Option("--fast", "-F", help="Scan the top popular ports")] = False,
    service: Annotated[bool, typer.Option("--version-scan", "-sV", help="Version Detection")] = False,
):
    validate_input(ports, fast)
    validate_tool("nmap")
    validate_target(target)
    tags = {
        ports: ports,
        fast: fast,
        service: service
    }
    runner_tool("nmap", target, tags)
