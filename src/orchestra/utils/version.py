import typer


def version_callback(value: bool, __version__):
    if value:
        print(f"Orchestra CLI version: {__version__}")
        raise typer.Exit()