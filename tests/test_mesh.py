import numpy as np
import pytest

from foliage_lod import generate_lods


def test_budget_geometry_and_wind_contract_at_each_lod():
    budgets = (641, 261, 97)
    for budget, mesh in zip(budgets, generate_lods(triangle_budgets=budgets)):
        assert 0 <= budget - len(mesh.triangles) < 4
        assert np.all(mesh.triangles >= 0) and mesh.triangles.max() < len(mesh.positions)
        assert len(mesh.leaf_triangles) == len(mesh.triangles)
        assert mesh.positions.shape == mesh.normals.shape == mesh.wind.shape
        assert mesh.uv.shape == (len(mesh.positions), 2)
        np.testing.assert_allclose(np.linalg.norm(mesh.normals, axis=1), 1, rtol=1e-6)
        assert np.isfinite(mesh.positions).all() and np.isfinite(mesh.wind).all()
        assert np.all((mesh.wind >= 0) & (mesh.wind <= 1))
        roots = mesh.positions[:, 2] == 0
        assert roots.any() and not mesh.wind[roots, 0].any()
        assert not mesh.wind[mesh.triangles[~mesh.leaf_triangles], 1:].any()
        vertices = mesh.positions[mesh.triangles]
        area = np.cross(vertices[:, 1] - vertices[:, 0], vertices[:, 2] - vertices[:, 0])
        assert (np.linalg.norm(area, axis=1) > 0).all()


def test_seed_is_reproducible_and_changes_the_canopy():
    original, *_ = generate_lods(seed=9)
    repeat, *_ = generate_lods(seed=9)
    changed, *_ = generate_lods(seed=10)
    np.testing.assert_array_equal(original.positions, repeat.positions)
    np.testing.assert_array_equal(original.wind, repeat.wind)
    assert not np.array_equal(original.positions, changed.positions)


def test_budget_validation_and_minimum_case():
    for budgets in ((400, 100, 100), (80, 60, 30), (100, 10), (90, 55, 23)):
        with pytest.raises(ValueError, match="budget"):
            generate_lods(triangle_budgets=budgets)
    result = generate_lods(triangle_budgets=(84, 50, 26))
    assert [len(mesh.triangles) for mesh in result] == [84, 50, 26]
