# toio_rmf_maps

toioプレイマット用のOpen-RMF地図資材(building.yaml / navグラフ)。

- `maps/toio_a3/` / `maps/toio_a4/`: traffic-editor形式の `*.building.yaml` と
  floorplan画像(toio_navigationのmap画像と同一)
- ビルド時に `building_map_generator nav` でnavグラフ(`nav_graphs/0.yaml`)を自動生成
- `scripts/verify_alignment.py`: **RMF座標系 = Nav2 map座標系(恒等変換)** の検証。
  navグラフ頂点座標とNav2 map.yaml(resolution/origin)・floorplan画像の一致を突合する
  (pytestとしても実行される)

## 座標系の設計(重要)

traffic-editorの座標規約(`y_m = -y_px * scale`)とNav2 mapの規約が一致する条件は

```
scale == resolution かつ origin == [0, -画像高さpx * resolution]
```

toio_navigationの地図はこの条件を満たすため、フリートアダプタでの座標変換は不要。

## navグラフ頂点(A3)

`charger_1` / `charger_2`(充電・パーキング)、`patrol_A`〜`patrol_D`(巡回先)

## ドキュメント

各マップの構成・頂点座標・レーン・座標系の詳細は
[docs/maps.md](docs/maps.md)(図解あり)を参照。

## ビルド・検証

```bash
colcon build --symlink-install --packages-select toio_rmf_maps
python3 scripts/verify_alignment.py
```

関連: [toio_fleet_adapter](https://github.com/atinfinity/toio_fleet_adapter) /
[toio_rmf_bringup](https://github.com/atinfinity/toio_rmf_bringup)
