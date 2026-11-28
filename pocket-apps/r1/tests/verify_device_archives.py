"""Compare released native frames on MicroPython; run via host CPython."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

TESTS = Path(__file__).resolve().parent


def execute(mp, files, test, heap, *args):
    env = dict(os.environ, MICROPYPATH=str(files))
    cmd = [str(mp), "-X", "heapsize=%d" % heap, str(TESTS/test)]
    cmd.extend(str(v) for v in args)
    result = subprocess.run(cmd, cwd=files.parent, env=env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError("%s\n%s" % (" ".join(cmd), result.stdout))
    return result.stdout


def verify(directory, mp):
    baseline = {}
    report = {}
    for kind in ("source", "mpy"):
        archive_path = directory/("LAB-Pocket-Apps-device-%s-r1.zip" % kind)
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            files = root/"package"
            with ZipFile(archive_path) as archive:
                assert archive.testzip() is None
                archive.extractall(files)
            for size in (480, 720):
                for band in (0, 32, 47):
                    # 47 exercises unequal final bands at both panel sizes.
                    if band:
                        heap = (320 if band == 32 else 352) * 1024
                    else:
                        heap = (1024 if size == 480 else 1536) * 1024
                    name = "%s-%d-%d" % (kind, size, band)
                    output = execute(mp, files, "check_native_bands.py", heap, size, band)
                    hashes = dict(row.split() for row in output.splitlines())
                    heap_free = int(hashes.pop("heap_free"))
                    assert len(hashes) == 17, name
                    if size in baseline:
                        for scene, value in baseline[size].items():
                            assert hashes.get(scene) == value, (name, scene)
                    else:
                        baseline[size] = hashes
                    # Include the live-RTC service, peripheral bindings and binary capture path.
                    photos = root/("photos-" + name)
                    execute(mp, files, "check_board_port.py", heap, photos, size, band)
                    report[name] = {"heap": heap, "free_after_scenes": heap_free}
                    print("%s: 17 native frame hashes and peripheral integration passed, %d / %d bytes free"
                          % (name, heap_free, heap))
    return {"scenes": baseline, "runs": report}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Directory containing both device archives")
    parser.add_argument("micropython", type=Path, help="Unix port compiled with framebuf")
    parser.add_argument("--json", type=Path, help="Save test results")
    args = parser.parse_args()
    result = verify(args.directory.resolve(), args.micropython.resolve())
    if args.json:
        args.json.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
