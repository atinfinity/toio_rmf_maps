# 関連パッケージとの関係と座標系の設計

`toio_rmf_maps` がtoioのOpen-RMF構成の中でどの位置にあるか、
また地図の座標系をどう設計しているかをまとめます。

## 関連パッケージとの関係

```mermaid
flowchart TB
    MAPS["<b>toio_rmf_maps</b><br/>building.yaml / navグラフ"]

    subgraph RMF["Open-RMF層"]
        CORE["RMFコア<br/>building_map_server /<br/>traffic_schedule / task_dispatcher"]
        FA["toio_fleet_adapter<br/>(EasyFullControl)"]
    end

    subgraph ROBOT["ロボット層"]
        NAV["toio_navigation<br/>(Nav2 + map.yaml / map画像)"]
        REAL["toio_ros2<br/>(BLE / 実機)"]
        SIM["toio_gazebo +<br/>toio_description<br/>(シミュレーション)"]
    end

    BR["toio_rmf_bringup<br/>(一括起動)"]

    MAPS -->|building.yaml| CORE
    MAPS -->|nav_graphs/0.yaml| FA
    NAV -->|map画像・resolution / origin<br/>を一致させる| MAPS
    CORE <--> FA
    FA -->|NavigateToPose| NAV
    NAV -->|cmd_vel| REAL
    NAV -->|cmd_vel| SIM
    REAL -.->|pose| FA
    SIM -.->|TF| FA
    BR -.->|launch| RMF
    BR -.->|launch| ROBOT
```

本パッケージは**地図資材のみ**を提供し、ノードは持たない。

| パッケージ | このパッケージとの関係 |
| --- | --- |
| [toio_rmf_bringup](https://github.com/atinfinity/toio_rmf_bringup) | `mat:=a3` / `a4` に応じて `building.yaml` とnavグラフのパスを解決し、全体を一括起動 |
| Open-RMF (`building_map_server`) | `maps/toio_<mat>/toio_<mat>.building.yaml` を読み込みフロアプランを配信 |
| [toio_fleet_adapter](https://github.com/atinfinity/toio_fleet_adapter) | `maps/toio_<mat>/nav_graphs/0.yaml` をフリートのnavグラフとして読み込む |
| [toio_navigation](https://github.com/atinfinity/toio_navigation) | Nav2用のmap.yaml / map画像の供給元。floorplan画像は同一で、座標系も一致させている |
| [toio_ros2](https://github.com/atinfinity/toio_ros2) / [toio_gazebo](https://github.com/atinfinity/toio_gazebo) | 実機・シミュレーションのロボット層(本パッケージとの直接の依存は無い) |
| [toio_rmf_map_editor](https://github.com/atinfinity/toio_rmf_map_editor) | `building.yaml` を編集・検証する GUI / CLI。地図を変えるときはこれで編集し、`toio-rmf-map-validate` で dock 制約と Nav2 座標系の一致を確認する(CI でも実行) |

関連パッケージのブランチは、toio_ros2 / toio_navigation が `jazzy`、
toio_description / toio_gazebo が `main` です。

## 座標系の設計(重要)

traffic-editorの座標規約(`y_m = -y_px * scale`)とNav2 mapの規約が一致する条件は

```
scale == resolution かつ origin == [0, -画像高さpx * resolution]
```

toio_navigationの地図はこの条件を満たすため、フリートアダプタでの座標変換は不要です。
各マップの具体的な数値や頂点座標は [maps.md](maps.md) を参照してください。

関連: [docs/maps.md](maps.md)(各マップの頂点・レーン・座標系の詳細) /
[toio_fleet_adapter](https://github.com/atinfinity/toio_fleet_adapter) /
[toio_rmf_bringup](https://github.com/atinfinity/toio_rmf_bringup)
