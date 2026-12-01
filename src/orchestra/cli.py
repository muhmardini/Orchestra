from typing import Annotated
import typer
import sys
import re
from orchestra.validators.validate_ports import validate_ports, validate_input
from orchestra.validators.validate_tools import validate_tool
from orchestra.validators.validate_target import validate_target
from orchestra.core import runner_tool
from orchestra.utils.version import version_callback
from orchestra.core import automatic



app = typer.Typer()

@app.command()
def main(
    ctx: typer.Context,
    target: Annotated[str, typer.Argument(help="target you want to run the scan on")],
    nuclei: Annotated[bool, typer.Argument(help="use nuclei")] = True,
    b4pass: Annotated[bool, typer.Argument(help="use b4pass")] = True,
    astf: Annotated[bool, typer.Argument(help="use astf")] = True,
    ruvexara: Annotated[bool, typer.Argument("-r", help="use ruvexara")] = False,  
):
    if ctx.invoked_subcommand is not None:
        return
    tools = []
    if nuclei:
        tools.append("nuclei")
    if b4pass:
        tools.append("b4pass")
    if astf:
        tools.append("astf")
    if ruvexara:
        tools.append("ruvexara")
    automatic(target, tools)
    

@app.command()
def nmap(
    ctx: typer.Context,
    target: Annotated[str, typer.Argument(help="Nmap target you want to scan (IP, Domain, CIDR) 'example.com'")],
    ports: Annotated[str | None, typer.Option("--ports", "-p", callback=[validate_input, validate_ports], help="Ports to scan 22 22,80 1-1000 22,80,100-1000")] = None,
    fast: Annotated[bool, typer.Option("--fast", "-F", help="Scan the top popular ports")] = False,
    service: Annotated[bool, typer.Option("--version-scan", "-sV", help="Version Detection")] = False,
    t_version: Annotated[bool | None, typer.Option("--version", help="Nmap version", callback=version_callback, is_eager=True)] = None,
):
    if ctx.resilient_parsing:
        return
    validate_input(ports, fast)
    # validate_tool("nmap")
    validate_target(target)
    tags = {
        "ports": ports,
        "fast": fast,
        "service": service
    }
    runner_tool("nmap", target, tags)
