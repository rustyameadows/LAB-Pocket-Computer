#!/usr/bin/env python3
"""Build reproducible Pocket Suite device archives using the standard library."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
MODULES = ("board_port", "board_runtime", "services", "suite", "visual", "instruments",
           "tools_games", "messenger", "companion")
TYPE_ASSETS = ("LICENSE-DejaVu.txt", "sans480.a4", "sans480.idx", "sans720.a4", "sans720.idx")


def member(zip_file, name, data):
    info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    zip_file.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)


def build(out, cross=None):
    out.mkdir(parents=True, exist_ok=True)
    kind = "mpy" if cross else "source"
    target = out / ("LAB-Pocket-Apps-device-%s-r1.zip" % kind)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        staged = Path(tmp)/"device.zip"
        with ZipFile(staged, "w") as archive:
            for module in MODULES:
                name = module + ".py"
                source = ROOT / name
                if cross:
                    binary = Path(tmp)/(module + ".mpy")
                    subprocess.run([str(cross), "-s", name, "-o", str(binary), str(source)], check=True)
                    member(archive, binary.name, binary.read_bytes())
                else:
                    member(archive, name, source.read_bytes())
            type_dir = ROOT / "type"
            for name in TYPE_ASSETS:
                member(archive, "type/" + name, (type_dir/name).read_bytes())
            member(archive, "BOARD-r1.md", (ROOT/"BOARD-r1.md").read_bytes())
            member(archive, "pocket_config_example.py", (ROOT/"pocket_config_example.py").read_bytes())
        staged.replace(target)
    print(target.name, hashlib.sha256(target.read_bytes()).hexdigest())
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mpy-cross", type=Path)
    args = parser.parse_args()
    build(args.output)
    if args.mpy_cross:
        build(args.output, args.mpy_cross.resolve())
