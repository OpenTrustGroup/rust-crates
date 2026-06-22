#!/usr/bin/env python3

import argparse
import pathlib
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--generator", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--checked-in", required=True)
    parser.add_argument("--generated", required=True)
    parser.add_argument("--stamp", required=True)
    args = parser.parse_args()

    generated = pathlib.Path(args.generated)
    stamp = pathlib.Path(args.stamp)
    generated.parent.mkdir(parents=True, exist_ok=True)
    stamp.parent.mkdir(parents=True, exist_ok=True)

    subprocess.check_call([
        sys.executable,
        args.generator,
        "--manifest",
        args.manifest,
        "--output",
        args.generated,
    ])

    checked_in_contents = pathlib.Path(args.checked_in).read_text(
        encoding="utf-8")
    generated_contents = generated.read_text(encoding="utf-8")
    if generated_contents != checked_in_contents:
        sys.stderr.write("crate_graph.gni is not generated from crate_graph.json\n")
        return 1

    stamp.write_text("ok\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
