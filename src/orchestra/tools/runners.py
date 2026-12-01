import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed

def run_tool(cmd):
    with subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    ) as process:
        for line in process.stdout:
            print(f"[{line}]", end="")
    return process.returncode

def run_parallel(tools: list, cmd):
    with ThreadPoolExecutor(max_workers=len(tools)) as executor:
        executor.submit(run_tool, cmd)