#!/usr/bin/python3
"""Register this checkout's Pocket Playground in the current user's app menu."""
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def exec_argument(value):
    escaped = str(value).replace("%", "%%")
    for symbol in ('\\', '"', '`', '$'):
        escaped = escaped.replace(symbol, '\\' + symbol)
    return '"' + escaped.replace('\\', '\\\\') + '"'


def install():
    source = Path(__file__).resolve().parent
    applications = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "applications"
    applications.mkdir(exist_ok=True, parents=True)
    destination = applications / "us.lab.PocketAppPlayground.desktop"
    contents = "\n".join((
        "[Desktop Entry]",
        "Type=Application",
        "Name=LAB Pocket Playground",
        "Comment=Run the Pocket computer application suite and test its controls",
        "Exec=/usr/bin/python3 " + exec_argument(source / "playground.py"),
        "Icon=" + str(source / "design" / "LAB-Pocket-playground-icon-r1.png"),
        "Terminal=false",
        "StartupNotify=true",
        "StartupWMClass=us.lab.PocketAppPlayground",
        "Categories=Development;",
        "",
    ))
    with NamedTemporaryFile("w", dir=applications, delete=False, encoding="utf-8") as file:
        file.write(contents)
        temporary = Path(file.name)
    temporary.chmod(0o644)
    temporary.replace(destination)
    print(destination)


if __name__ == "__main__":
    install()
