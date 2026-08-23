# toio_rmf_maps

[![colcon-test](https://github.com/atinfinity/toio_rmf_maps/actions/workflows/colcon-test.yml/badge.svg)](https://github.com/atinfinity/toio_rmf_maps/actions/workflows/colcon-test.yml)

toioプレイマット(A3 / A4)用のOpen-RMF地図資材(`building.yaml` / navグラフ)です。
地図データだけを提供するパッケージで、ノードは持ちません。

- `maps/toio_a3/`, `maps/toio_a4/`: traffic-editor形式の `*.building.yaml` とfloorplan画像
- ビルド時に `building_map_generator nav` でnavグラフ(`nav_graphs/0.yaml`)を自動生成
- `scripts/verify_alignment.py`: RMF座標系とNav2 map座標系が一致していることを検証(pytestとしても実行)。
  `toio-rmf-map-validate --map-yaml` と一部重なるが役割が違う: validate は **ビルド前の
  `building.yaml` 単体**の静的検査(頂点・レーン・dock 制約・計測スケール・Nav2 座標系)、
  verify_alignment は **ビルドで生成した navグラフ**と Nav2 マップ画像の突き合わせ。
  座標系の条件(resolution / origin)は両方で見る(前者は編集時、後者は生成物で)

## 対応環境

| 項目 | バージョン |
| --- | --- |
| OS | Ubuntu 24.04 |
| ROS 2 | Jazzy Jalisco |
| Open-RMF | Jazzyのバイナリ(`ros-jazzy-rmf-dev`) |
| Gazebo | Harmonic(シミュレーションを使う場合のみ) |

環境構築手順は [toio_rmf_bringup/docs/SETUP.md](https://github.com/atinfinity/toio_rmf_bringup/blob/main/docs/SETUP.md) を参照してください。

## ビルド・検証

```bash
colcon build --symlink-install --packages-select toio_rmf_maps
python3 scripts/verify_alignment.py
```

## ドキュメント

| ドキュメント | 内容 |
| --- | --- |
| [docs/maps.md](docs/maps.md) | 各マップの構成・頂点座標・レーン・ドック、マップの追加・変更方法(図解あり) |
| [docs/architecture.md](docs/architecture.md) | 関連パッケージ(toio_rmf_bringup / toio_fleet_adapter / toio_navigation など)との関係、座標系の設計 |

## 関連リポジトリ

- [toio_rmf_bringup](https://github.com/atinfinity/toio_rmf_bringup): 全体の一括起動
- [toio_fleet_adapter](https://github.com/atinfinity/toio_fleet_adapter): navグラフを読み込むフリートアダプタ
- [toio_navigation](https://github.com/atinfinity/toio_navigation): Nav2用map.yaml / map画像の供給元
- [toio_rmf_map_editor](https://github.com/atinfinity/toio_rmf_map_editor): `building.yaml` の編集・検証ツール(`toio-rmf-map-validate` は CI でも実行)
