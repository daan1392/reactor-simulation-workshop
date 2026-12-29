#!/usr/bin/env python3
"""Make a small OpenMC library from the full ENDF/B-VIII.0 HDF5 library.

Copies only the nuclides in nuclides.txt and only the temperatures asked for.
The cross sections themselves are not changed.

    python build_library.py FULL_LIBRARY_DIR OUTPUT_DIR
"""
import argparse
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import h5py

TEMPERATURE = re.compile(r"^(\d+)K$")


def wanted(available, targets):
    """Temperature labels closest to each target (thermal data use other grids)."""
    values = [int(TEMPERATURE.match(t)[1]) for t in available]
    return {f"{min(values, key=lambda v: abs(v - t))}K" for t in targets}


def copy(source, target, keep):
    target.attrs.update(source.attrs)
    for name, item in source.items():
        if TEMPERATURE.match(name) and name not in keep:
            continue
        if isinstance(item, h5py.Group):
            copy(item, target.create_group(name), keep)
        else:
            source.copy(name, target)


def trim(job):
    source, target, targets = job
    target.parent.mkdir(parents=True, exist_ok=True)
    with h5py.File(source) as old, h5py.File(target, "w", libver=("v110", "v110")) as new:
        group = next(iter(old.values()))
        # libver above: readable with HDF5 1.10, the version in the Docker image
        # 0K elastic scattering data are kept: OpenMC uses them for resonance upscattering
        copy(old, new, wanted(group["kTs"], targets) | {"0K"})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("library", type=Path, help="folder with the full cross_sections.xml")
    parser.add_argument("output", type=Path)
    parser.add_argument("--nuclides", type=Path, default=Path(__file__).with_name("nuclides.txt"))
    parser.add_argument("--temperatures", type=int, nargs="+", default=[294, 600, 900, 1200])
    args = parser.parse_args()

    names = {w for line in args.nuclides.read_text().splitlines() for w in line.split("#")[0].split()}
    root = ET.parse(args.library / "cross_sections.xml").getroot()
    jobs, found = [], set()
    for entry in list(root):
        name = entry.get("materials")
        if entry.get("type") in ("neutron", "thermal") and name in names:
            found.add(name)
            jobs.append((args.library / entry.get("path"), args.output / entry.get("path"), args.temperatures))
        else:
            root.remove(entry)

    with ProcessPoolExecutor() as pool:
        list(pool.map(trim, jobs))
    ET.ElementTree(root).write(args.output / "cross_sections.xml")

    size = sum(target.stat().st_size for _, target, _ in jobs) / 1e6
    print(f"{len(found)} files, {size:.0f} MB")
    if names - found:
        print("Not in this library:", ", ".join(sorted(names - found)))


if __name__ == "__main__":
    main()
