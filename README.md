# Foliage LOD

[English](README.en.md) · [CI](https://github.com/khrtz/foliage-lod/actions/workflows/ci.yml) · [Releases](https://github.com/khrtz/foliage-lod/releases)

![同じ樹形から生成した LOD0、LOD1、LOD2 のメッシュを三角形数とともに比較する](docs/overview.png)

1つの乱数シードから、太さの変わる幹と枝、葉カードで構成した木のメッシュを3段階生成する Python ライブラリです。指定された三角形数を上限として、LOD ごとに管の分割数と葉カードの形状を切り替えます。

## インストール

Python 3.10 以上。実行時の依存は NumPy です。

```sh
python -m pip install https://github.com/khrtz/foliage-lod/releases/download/v0.1.0/foliage_lod-0.1.0-py3-none-any.whl
```

## 使い方

```python
from foliage_lod import generate_lods

for lod, mesh in enumerate(generate_lods(seed=42, triangle_budgets=(640, 260, 96))):
    print(lod, mesh.positions.shape, len(mesh.triangles), mesh.wind.shape)
    assert len(mesh.wind) == len(mesh.positions)
```

- 座標系は Z-up で根元が原点です。各メッシュから頂点座標、法線、UV、三角形インデックス、葉の面マスクを取得できます。葉カードはレンダラーで両面マテリアルを割り当てる想定です。
- `wind` の3列は曲がり・葉のばたつき・位相です。シェーダーに渡して利用できます。LOD0 は交差カード、LOD1/2 は片面形状の1枚カードを使います。パーツ単位で予算を割り当てるため未使用の三角形枠が残る場合があります。
- デモには OBJ 出力があります。OBJ は形状確認用で、風の頂点属性はライブラリの配列から取得してください。

## デモとテスト

図は合成入力を使ったデモの実行結果です。 [デモのソース](examples/demo.py)

```sh
python -m pip install -e ".[test]"
python -m pytest
python examples/demo.py --obj-dir preview
```

[MIT License](LICENSE)
