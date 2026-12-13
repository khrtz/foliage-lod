# Foliage LOD

[日本語](README.md) · [CI](https://github.com/khrtz/foliage-lod/actions/workflows/ci.yml) · [Releases](https://github.com/khrtz/foliage-lod/releases)

![Three outputs from the same seeded tree skeleton, shown with their triangle counts.](docs/overview.png)

Generate three budgeted 3D foliage meshes from one seeded tree skeleton. The library builds tapered trunks and branches, scatters foliage cards in the canopy, and emits per-vertex wind attributes.

## Install

Python 3.10 or newer. NumPy is the only runtime dependency.

```sh
python -m pip install https://github.com/khrtz/foliage-lod/releases/download/v0.1.0/foliage_lod-0.1.0-py3-none-any.whl
```

## Quickstart

```python
from foliage_lod import generate_lods

for lod, mesh in enumerate(generate_lods(seed=42, triangle_budgets=(640, 260, 96))):
    print(lod, mesh.positions.shape, len(mesh.triangles), mesh.wind.shape)
    assert len(mesh.wind) == len(mesh.positions)
```

- Meshes use Z-up with the base at the origin. Each exposes positions, normals, UVs, triangle indices, and a leaf-face mask. Render leaf cards with a double-sided material.
- The three `wind` columns are bend, leaf flutter, and phase. LOD0 uses crossed cards; LOD1 and LOD2 use one quad per card. Budgets are strict upper bounds, and an incomplete part can leave unused triangles.
- The demo exports OBJ for geometry inspection. To drive a wind shader, use the arrays directly or pass them through your own exporter.

## Demo and tests

The figure uses outputs from the demo on synthetic inputs. [Demo source](examples/demo.py)

```sh
python -m pip install -e ".[test]"
python -m pytest
python examples/demo.py --obj-dir preview
```

[MIT License](LICENSE)
