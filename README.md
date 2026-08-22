# toio_rmf_maps

[![colcon-test](https://github.com/atinfinity/toio_rmf_maps/actions/workflows/colcon-test.yml/badge.svg)](https://github.com/atinfinity/toio_rmf_maps/actions/workflows/colcon-test.yml)

toioプレイマット用のOpen-RMF地図資材(building.yaml / navグラフ)。

- `maps/toio_a3/` / `maps/toio_a4/`: traffic-editor形式の `*.building.yaml` と
  floorplan画像(toio_navigationのmap画像と同一)
- ビルド時に `building_map_generator nav` でnavグラフ(`nav_graphs/0.yaml`)を自動生成
- `scripts/verify_alignment.py`: **RMF座標系 = Nav2 map座標系(恒等変換)** の検証。
  navグラフ頂点座標とNav2 map.yaml(resolution/origin)・floorplan画像を突き合わせ、
  一致を確認する(pytestとしても実行される)

## 対応環境

| 項目 | バージョン |
| --- | --- |
| OS | Ubuntu 24.04 |
| ROS 2 | Jazzy Jalisco |
| Open-RMF | Jazzyのバイナリ(`ros-jazzy-rmf-dev`) |
| Gazebo | Harmonic(シミュレーションを使う場合のみ) |

関連パッケージ(toio_ros2 / toio_navigation)は `jazzy` ブランチ、
toio_description / toio_gazebo は `main` ブランチを使用する。
環境構築手順は [toio_rmf_bringup/docs/SETUP.md](https://github.com/atinfinity/toio_rmf_bringup/blob/main/docs/SETUP.md) を参照。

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
