"""Print triangle counts and optionally export a viewable OBJ per LOD."""

import argparse
from pathlib import Path

from foliage_lod import FoliageMesh, generate_lods


def save_obj(mesh: FoliageMesh, target: Path) -> None:
    with target.open("w", encoding="utf-8", newline="\n") as file:
        for x, y, z in mesh.positions:
            print(f"v {x:.7g} {y:.7g} {z:.7g}", file=file)
        for u, v in mesh.uv:
            print(f"vt {u:.7g} {v:.7g}", file=file)
        for x, y, z in mesh.normals:
            print(f"vn {x:.7g} {y:.7g} {z:.7g}", file=file)
        group = None
        for triangle, leaf in zip(mesh.triangles, mesh.leaf_triangles):
            part = "leaf_cards" if leaf else "wood"
            if group != part:
                print(f"g {part}", file=file)
                group = part
            indices = [int(i) + 1 for i in triangle]
            print("f " + " ".join(f"{i}/{i}/{i}" for i in indices), file=file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--obj-dir", type=Path)
    args = parser.parse_args()
    if args.obj_dir:
        args.obj_dir.mkdir(parents=True, exist_ok=True)
    for i, mesh in enumerate(generate_lods()):
        leaves = int(mesh.leaf_triangles.sum())
        total = len(mesh.triangles)
        print(f"LOD{i}: {total} triangles ({leaves} leaves, {total - leaves} wood)")
        if args.obj_dir:
            save_obj(mesh, args.obj_dir / f"foliage-lod{i}.obj")
