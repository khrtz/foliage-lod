from __future__ import annotations

from dataclasses import dataclass
from math import cos, isfinite, pi, sin, sqrt
from operator import index
from typing import Sequence

import numpy as np
from numpy.typing import NDArray

Vector = NDArray[np.float64]


@dataclass(frozen=True)
class FoliageMesh:
    positions: NDArray[np.float32]
    normals: NDArray[np.float32]
    uv: NDArray[np.float32]
    wind: NDArray[np.float32]
    triangles: NDArray[np.int32]
    leaf_triangles: NDArray[np.bool_]


def _unit(vector: Vector) -> Vector:
    return vector / np.linalg.norm(vector)


def _side(tangent: Vector) -> Vector:
    up = np.array([0.0, 0.0, 1.0]) if abs(tangent[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    return _unit(np.cross(up, tangent))


class _MeshBuilder:
    def __init__(self, height: float):
        self.height = height
        self.positions: list[Vector] = []
        self.normals: list[Vector] = []
        self.uv: list[tuple[float, float]] = []
        self.wind: list[tuple[float, float, float]] = []
        self.triangles: list[tuple[int, int, int]] = []
        self.leaves: list[bool] = []

    def vertex(self, p: Vector, n: Vector, uv: tuple[float, float], leaf: bool, phase: float = 0) -> int:
        self.positions.append(p)
        self.normals.append(n)
        self.uv.append(uv)
        bend = max(0.0, min(1.0, p[2] / self.height)) ** 2
        flutter = min(1.0, float(np.linalg.norm(p[:2])) / (0.5 * self.height)) if leaf else 0.0
        self.wind.append((bend, flutter, phase))
        return len(self.positions) - 1

    def quad(self, a: int, b: int, c: int, d: int, leaf: bool) -> None:
        self.triangles.extend(((a, b, c), (a, c, d)))
        self.leaves.extend((leaf, leaf))

    def tube(self, points: Vector, radii: Vector, sides: int, *, level_base: bool = False) -> None:
        start = len(self.positions)
        previous = None
        for i, (center, radius) in enumerate(zip(points, radii)):
            tangent = _unit(points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)])
            if level_base and i == 0:
                tangent = np.array([0.0, 0.0, 1.0])
            projected = None if previous is None else previous - float(previous @ tangent) * tangent
            if projected is None or np.linalg.norm(projected) < 1e-10:
                axis = _side(tangent)
            else:
                axis = _unit(projected)
            other = np.cross(tangent, axis)
            previous = axis
            for j in range(sides + 1):
                u = j / sides
                normal = cos(2 * pi * u) * axis + sin(2 * pi * u) * other
                self.vertex(center + radius * normal, normal, (u, i / (len(points) - 1)), False)
        stride = sides + 1
        for i in range(len(points) - 1):
            for j in range(sides):
                a = start + i * stride + j
                self.quad(a, a + 1, a + stride + 1, a + stride, False)

    def card(self, center: Vector, radial: Vector, width: float, crossed: bool, phase: float) -> None:
        width_axis = _side(radial)
        up = np.cross(radial, width_axis)
        axes = ((width_axis, radial), (radial, -width_axis)) if crossed else ((width_axis, radial),)
        for axis, facing in axes:
            normal = _unit(0.75 * radial + 0.25 * facing)
            ids = []
            for u, v in ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)):
                p = center + width * ((u - 0.5) * axis + 1.2 * (v - 0.5) * up)
                ids.append(self.vertex(p, normal, (u, v), True, phase))
            self.quad(*ids, leaf=True)

    def mesh(self) -> FoliageMesh:
        return FoliageMesh(
            np.asarray(self.positions, dtype=np.float32),
            np.asarray(self.normals, dtype=np.float32),
            np.asarray(self.uv, dtype=np.float32),
            np.asarray(self.wind, dtype=np.float32),
            np.asarray(self.triangles, dtype=np.int32),
            np.asarray(self.leaves, dtype=bool),
        )


def _trunk(height: float, lean: Vector, locations: Vector) -> Vector:
    xy = (locations[:, None] ** 1.7) * lean
    return np.column_stack((xy, locations * height * 0.94))


def generate_lods(
    *, seed: int = 42, height: float = 5, triangle_budgets: Sequence[int] = (640, 260, 96)
) -> tuple[FoliageMesh, FoliageMesh, FoliageMesh]:
    """Generate three tree meshes from a shared skeleton and canopy stream."""
    if not isfinite(height) or not 1e-6 <= height <= 1e30:
        raise ValueError("height must be finite and in [1e-6, 1e30]")
    if isinstance(seed, (bool, np.bool_)):
        raise ValueError("seed must be a nonnegative integer")
    seed = index(seed)
    if seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    settings = ((8, 5, 3, True, 0.15), (6, 4, 2, False, 0.19), (4, 3, 1, False, 0.23))
    if len(triangle_budgets) != 3:
        raise ValueError("provide three LOD budgets")
    budgets = tuple(index(budget) for budget in triangle_budgets)
    if not budgets[0] > budgets[1] > budgets[2]:
        raise ValueError("budgets must decrease from LOD0 to LOD2")
    for budget, (sides, rings, _, crossed, _) in zip(budgets, settings):
        if budget < 2 * sides * rings + (4 if crossed else 2):
            raise ValueError("each budget must fit the base trunk and at least one foliage card")

    skeleton = np.random.default_rng(seed)
    lean = skeleton.uniform(-0.10, 0.10, size=2) * height
    branches = []
    centers = []
    for i, location in enumerate(np.linspace(0.44, 0.84, 7)):
        origin = _trunk(height, lean, np.array([location]))[0]
        angle = i * 2.39996323 + skeleton.uniform(-0.23, 0.23)
        reach = height * ((1 - location) * 0.55 + 0.06)
        delta = np.array([cos(angle) * reach, sin(angle) * reach, height * (0.29 - location * 0.22)])
        branches.append((origin, delta))
        centers.append(origin + delta * 0.82)
    centers.append(_trunk(height, lean, np.array([0.91]))[0])

    meshes = []
    for budget, (sides, rings, limbs, crossed, card_size) in zip(budgets, settings):
        builder = _MeshBuilder(height)
        t = np.linspace(0, 1, rings + 1)
        radii = height * (0.007 + 0.041 * (1 - t) ** 1.4)
        builder.tube(_trunk(height, lean, t), radii, sides, level_base=True)
        limb_sides = max(3, sides - 2)
        branch_cost = 2 * limb_sides * limbs
        card_cost = 4 if crossed else 2
        allowance = min(budget - card_cost, max(len(builder.triangles), budget // 2))
        branch_count = min(len(branches), (allowance - len(builder.triangles)) // branch_cost)
        for origin, delta in branches[:branch_count]:
            t = np.linspace(0, 1, limbs + 1)
            points = origin + t[:, None] * delta
            points[:, 2] += 0.025 * height * np.sin(pi * t)
            builder.tube(points, height * (0.003 + 0.014 * (1 - t)), limb_sides)

        cards = (budget - len(builder.triangles)) // card_cost
        canopy = np.random.default_rng(np.random.SeedSequence([seed, 1]))
        for i in range(cards):
            lobe = i % len(centers)
            z = canopy.uniform(-1, 1)
            angle = canopy.uniform(0, 2 * pi)
            horizontal = sqrt(max(0, 1 - z * z))
            radial = np.array([horizontal * cos(angle), horizontal * sin(angle), z])
            stretch = np.array([0.19, 0.19, 0.16]) * canopy.uniform(0.78, 1) * height
            center = centers[lobe] + radial * stretch
            size = height * card_size * canopy.uniform(0.72, 1.20)
            builder.card(center, radial, size, crossed, float(canopy.random()))
        meshes.append(builder.mesh())
    return meshes[0], meshes[1], meshes[2]
