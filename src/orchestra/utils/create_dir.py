from pathlib import Path

def create_folder(fqdn: str):
    output_dir = Path(f"{fqdn}-scanning-results").mkdir(exist_ok=True)
    return

def fill_folder(output_dir: Path, tool, fqdn, ext="html"):
    home = Path.home()
    dest = home / output_dir
    file = f"{tool}-{fqdn}-scan.{ext}"
    try:
        (home / file).rename(dest/ file)
        return True
    except OSError:
        return False
    