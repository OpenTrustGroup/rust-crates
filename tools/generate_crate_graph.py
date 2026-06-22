#!/usr/bin/env python3

import argparse
import json
import pathlib
import sys


def variable_name(crate):
    return crate.get("variable", "third_party_rust_crate_" + crate["name"].replace("-", "_"))


def label_dir_name(crate):
    label = crate["label"].split("(", 1)[0]
    return pathlib.PurePosixPath(label.split(":", 1)[0]).name


def root_target_names(crate):
    names = []

    def add_name(name):
        if name not in names:
            names.append(name)

    add_name(label_dir_name(crate))
    add_name(crate["name"])
    for alias in crate.get("root_aliases", []):
        add_name(alias)

    return names


def load_crates(path):
    with path.open(encoding="utf-8") as manifest:
        data = json.load(manifest)

    crates = {}
    root_targets = {}
    for crate in data["crates"]:
        name = crate["name"]
        if name in crates:
            raise ValueError("duplicate crate: " + name)
        crates[name] = crate

        for root_target in root_target_names(crate):
            if root_target in root_targets:
                raise ValueError("duplicate root target: " + root_target)
            root_targets[root_target] = name

    for crate in crates.values():
        for dep in crate.get("deps", []):
            if dep not in crates:
                raise ValueError(crate["name"] + " depends on unknown crate: " + dep)

    return crates


def sorted_crate_names(crates):
    names = []
    visiting = set()
    visited = set()

    def visit(name):
        if name in visited:
            return
        if name in visiting:
            raise ValueError("cycle in crate graph at: " + name)

        visiting.add(name)
        for dep in crates[name].get("deps", []):
            visit(dep)
        visiting.remove(name)
        visited.add(name)
        names.append(name)

    for name in crates:
        visit(name)

    return names


def transitive_deps(crates, name):
    deps = []
    seen = set()

    def add(dep):
        if dep in seen:
            return
        seen.add(dep)
        deps.append(dep)
        for transitive in crates[dep].get("deps", []):
            add(transitive)

    for dep in crates[name].get("deps", []):
        add(dep)

    return deps


def render_crate_graph(crates):
    lines = [
        "# Copyright 2026 The Fuchsia Authors. All rights reserved.",
        "# Use of this source code is governed by a BSD-style license that can be",
        "# found in the LICENSE file.",
        "",
    ]

    for name in sorted_crate_names(crates):
        crate = crates[name]
        lines += [
            variable_name(crate) + " = {",
            "  label = \"" + crate["label"] + "\"",
            "  name = \"" + crate["name"] + "\"",
        ]

        if "output_name" in crate:
            lines.append("  output_name = \"" + crate["output_name"] + "\"")

        if "output_prefix" in crate:
            lines.append("  output_prefix = \"" + crate["output_prefix"] + "\"")

        if "output_extension" in crate:
            lines.append("  output_extension = \"" + crate["output_extension"] + "\"")

        deps = transitive_deps(crates, name)
        if deps:
            lines.append("  transitive_deps = [")
            for dep in deps:
                lines.append("    " + variable_name(crates[dep]) + ",")
            lines.append("  ]")

        lines += [
            "}",
            "",
        ]

    lines.append("third_party_rust_crate_root_deps = [")
    for name in sorted_crate_names(crates):
        crate = crates[name]
        for root_target in root_target_names(crate):
            lines += [
                "  {",
                "    root_label = \"//third_party/rust-crates:" + root_target + "\"",
                "    root_target = \"" + root_target + "\"",
                "    extern_dep = " + variable_name(crate),
                "  },",
            ]
    lines.append("]")
    lines.append("")

    return "\n".join(lines)


def main():
    root = pathlib.Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default=str(root / "crate_graph.json"))
    parser.add_argument("--output", default=str(root / "crate_graph.gni"))
    args = parser.parse_args()

    crates = load_crates(pathlib.Path(args.manifest))
    pathlib.Path(args.output).write_text(render_crate_graph(crates), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
