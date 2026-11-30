from orchestra.tools.nmap import run_nmap
import subprocess
from orchestra.utils.fqdn_extract import extractor
from orchestra.utils.create_dir import create_folder, fill_folder
import concurrent.futures
import typing
from orchestra.config import User_Agent

class Tags(typing.TypedDict):
    token: typing.NotRequired[str]

# def runner_tool(tool: str, target: str, tags: dict):
#     match(tool):
#         case "nmap":
#             run_nmap(target, tags)
            
def automatic(target: str, options: list):
    tools = []
    if "nuclei" in options:
        tools.append("nuclei")
    if "b4pass" in options:
        tools.append("b4pass")
    if "astf" in options:
        tools.append("java -jar astf.jar")
    if "ruvexara" in options:
        tools.append("ruvexara")
        
    fqdn = extractor(target) # a function to extract the FQDN so the file name bee {tool}-{fqdn}-scan.html for example nuclei-website-example.html
    output_dir = create_folder(fqdn)
    nuclei_header = f"User-Agent: {User_Agent}"
    for tool in tools:
        cmd = [str(tool), "-u", str(target)]
        if tool is "b4pass":
            cmd.extend(["-o", f"{tool}-{fqdn}.html"])
            fill_folder(output_dir, tool, fqdn)
        if tool is "nuclei":
            cmd.extend(["-silent", "-stats", "-si", 1, "-as", "-rl", 15, "-c", 5, "-timeout", 5, "-H", nuclei_header, "-o", f"{tool}-{fqdn}-scan.log", "-je", f"{tool}-{fqdn}-scan.jsonl"])
            fill_folder(output_dir, tool, fqdn, "log")
            fill_folder(output_dir, tool, fqdn, "jsonl")
            # make every tool have its own function like nuclei so it can handle the html report generation
        if tool is "akca":
            cmd.extend(["-m", "full", "-f", "html", "-o", f"{tool}-{fqdn}-scan.html"])
            fill_folder(output_dir, tool, fqdn)
        if tool is "astf":
            cmd = ["java", "-jar", "astf.jar", "--target", str(target), "-f", "HTML", "-o", f"{tool}-{fqdn}-scan.html"]
        subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)
        
        
        