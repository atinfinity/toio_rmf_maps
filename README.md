# toio_rmf_maps

toioプレイマット用のOpen-RMF地図資材(building.yaml / navグラフ)。

- `maps/toio_a3/` / `maps/toio_a4/`: traffic-editor形式の `*.building.yaml` と
  floorplan画像(toio_navigationのmap画像と同一)
- ビルド時に `building_map_generator nav` でnavグラフ(`nav_graphs/0.yaml`)を自動生成
- `scripts/verify_alignment.py`: **RMF座標系 = Nav2 map座標系(恒等変換)** の検証。
  navグラフ頂点座標とNav2 map.yaml(resolution/origin)・floorplan画像の一致を突合する
  (pytestとしても実行される)

## 対応環境

- Ubuntu 24.04
- ROS 2 Jazzy
- Open-RMF(navグラフ生成に `rmf_building_map_tools` を使用)

## 関連パッケージとの関係

このパッケージは地図資材のみを提供し、ノードは持たない。
`building.yaml` はRMFの `building_map_server` が、生成された `nav_graphs/0.yaml` は
`toio_fleet_adapter` が読み込む(いずれも `toio_rmf_bringup` から一括起動される)。

```mermaid
flowchart LR
    MAPS["toio_rmf_maps<br/>(このリポジトリ)<br/>building.yaml<br/>nav_graphs/0.yaml"]

    subgraph RUN["toio_rmf_bringup が一括起動"]
        BMS["building_map_server<br/>(Open-RMF)"]
        FA["toio_fleet_adapter<br/>(EasyFullControl)"]
        NAV["toio_navigation<br/>Nav2 + map.yaml / map画像"]
        ROBOT["toio_ros2(実機)<br/>toio_gazebo(シミュレーション)"]

        FA -->|NavigateToPose| NAV
        NAV -->|cmd_vel| ROBOT
        ROBOT -.->|pose / TF| FA
    end

    MAPS -->|building.yaml| BMS
    MAPS -->|nav_graphs/0.yaml| FA
    MAPS <-.->|同一のmap画像・座標系が一致| NAV
```

| パッケージ | このパッケージとの関係 |
| --- | --- |
| [toio_rmf_bringup](https://github.com/atinfinity/toio_rmf_bringup) | `mat:=a3/a4` に応じて`building.yaml`とnavグラフのパスを解決し、全体を起動 |
| [toio_fleet_adapter](https://github.com/atinfinity/toio_fleet_adapter) | `nav_graphs/0.yaml` をフリートのnavグラフとして読み込む |
| [toio_navigation](https://github.com/atinfinity/toio_navigation) | Nav2用のmap.yaml/map画像の供給元。floorplan画像は同一で、座標系も一致させている |
| [toio_ros2](https://github.com/atinfinity/toio_ros2) / [toio_gazebo](https://github.com/atinfinity/toio_gazebo) | 実機・シミュレーションのロボット層(このパッケージとの直接の依存は無い) |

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
