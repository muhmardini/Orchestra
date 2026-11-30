import typer
import subprocess
from rich import print

def run_nmap(target, tags):
    cmd = []
    print(cmd)
    print(target)
    cmd.append(target)
    print("[bold red] Alert :boom: [/bold red]")
    print(tags['ports'])
    if tags['ports']:
        cmd += ["-p", tags['ports']]
    elif tags['fast']:
        cmd += ["-F"]
    print(f"[green]Running: [/green] {' '.join(cmd)}")
    result = subprocess.run(cmd)
    raise typer.Exit(code=result.returncode)