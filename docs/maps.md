# 提供マップの概要

`toio_rmf_maps` は、toioプレイマット上で複数のtoio Core CubeをOpen-RMFのフリートとして
動かすための**地図資材**を提供するパッケージです。マップそのもの(traffic-editor形式の
`*.building.yaml` とfloorplan画像)を持ち、ビルド時にOpen-RMF用のnavグラフを生成します。

## 1. マップ一覧

| マップ | プレイマット | 画像サイズ | 実寸 | 頂点 | レーン | レーン方向 |
| --- | --- | --- | --- | --- | --- | --- |
| `toio_a3` | A3サイズマット | 84 x 60 px | 0.420 x 0.300 m | 6 | 8 | 双方向 |
| `toio_a4` | A4サイズマット | 60 x 40 px | 0.300 x 0.200 m | 6 | 6 | 一方通行ループ + 双方向チャージャースパー |

どちらも解像度は **0.005 m/px (5 mm/px)** で、レベルは `L1` の1層のみです。`graph_idx` は
`0`(=1フリート分のnavグラフ `nav_graphs/0.yaml`)です。floorplan画像は白(走行可能)と
黒(壁)の2値で、外周1 px = 5 mmの枠だけが壁、内部に障害物はありません。

## 2. ファイル構成

```
toio_rmf_maps/
├── maps/
│   ├── toio_a3/
│   │   ├── toio_a3.building.yaml   # traffic-editor形式のマップ定義
│   │   └── toio_a3_map.png         # floorplan(toio_navigationのmap画像と同一)
│   └── toio_a4/
│       ├── toio_a4.building.yaml
│       └── toio_a4_map.png
├── scripts/
│   └── verify_alignment.py         # RMF座標系 == Nav2 map座標系 の検証
└── CMakeLists.txt                  # navグラフ生成 + install + pytest登録
```

## 3. ビルド時のデータフロー

`*.building.yaml` は成果物ではなく**入力**です。CMakeが各`building.yaml`について
`building_map_generator nav` を実行し、navグラフを生成してinstallします。

```mermaid
flowchart LR
    subgraph src["maps/ (このリポジトリが持つ入力)"]
        BY["*.building.yaml<br/>vertices / lanes / measurement"]
        PNG["*_map.png<br/>floorplan"]
    end
    GEN["building_map_generator nav<br/>(rmf_building_map_tools)"]
    NAV["nav_graphs/0.yaml<br/>メートル単位の頂点・レーン"]
    SHARE["share/toio_rmf_maps/maps/"]
    RMF["building_map_server /<br/>toio_fleet_adapter"]
    NAV2["toio_navigation<br/>map.yaml + 同一のmap画像"]
    VER["verify_alignment.py<br/>(pytest)"]

    BY --> GEN --> NAV --> SHARE --> RMF
    PNG --> SHARE
    BY -.-> VER
    NAV -.-> VER
    NAV2 -.-> VER
```

生成されるnavグラフの座標は**メートル**で、`building.yaml` のピクセル座標に
measurementから求めたスケールを掛けたものです。

## 4. 座標系

このパッケージの設計でもっとも重要なのは、**RMF座標系とNav2 map座標系を一致させ
(恒等変換)、フリートアダプタ側で座標変換を不要にしている**ことです。

![座標系](images/coordinate_frames.svg)

traffic-editorは画像左上を原点とし、`x = x_px * scale`、`y = -y_px * scale` で
メートル座標を作ります。一方Nav2は画像左下を基準に
`y = origin_y + (H - y_px) * resolution` とします。両者が全ピクセルで一致する条件は

```
scale == resolution  かつ  origin == [0, -H * resolution]
```

の2つだけで、toio_navigationの地図はこれを満たしています。

| マップ | scale (measurement由来) | Nav2 resolution | 必要なNav2 origin | マップが占める領域 |
| --- | --- | --- | --- | --- |
| `toio_a3` | 0.150 m / 30 px = 0.005 | 0.005 | `[0, -0.300]` | x: 0〜0.420, y: -0.300〜0 |
| `toio_a4` | 0.080 m / 16 px = 0.005 | 0.005 | `[0, -0.200]` | x: 0〜0.300, y: -0.200〜0 |

> **注**: scaleは`building.yaml`の`measurements`(2頂点間の実距離)から決まります。
> マップを追加する際はmeasurementを最低1つ入れてください(無いとスケールが定まりません)。

いずれの`y`も負値になります(原点が画像左上=マットの左上隅のため)。

## 5. `toio_a3`

![toio_a3 navグラフ](images/toio_a3_nav_graph.svg)

左右端に充電/パーキング地点、内側に4つの巡回地点を置き、
**外周リング + 縦2本の連絡レーン**という構成にしています。
リング状に一周できるうえ縦レーンで中央を横断できるため、
2地点間の経路の選択肢が多く、交通管制での迂回がしやすくなっています。

### 頂点

| idx | 名前 | ピクセル座標 | メートル座標 | 属性 |
| --- | --- | --- | --- | --- |
| 0 | `charger_1` | (12, 30) | (0.060, -0.150) | charger / parking_spot / holding_point |
| 1 | `patrol_A` | (32, 14) | (0.160, -0.070) | holding_point / 荷役ポイント※ |
| 2 | `patrol_B` | (62, 14) | (0.310, -0.070) | holding_point / 荷役ポイント※ |
| 3 | `patrol_C` | (32, 46) | (0.160, -0.230) | holding_point / 荷役ポイント※ |
| 4 | `patrol_D` | (62, 46) | (0.310, -0.230) | holding_point / 荷役ポイント※ |
| 5 | `charger_2` | (74, 30) | (0.370, -0.150) | charger / parking_spot / holding_point |

※荷役ポイント = `pickup_dispenser: toio_dispenser` / `dropoff_ingestor: toio_ingestor` の
vertex params。rmf-webダッシュボードのdeliveryフォームはこのパラメータから
pickup/dropoffの選択肢(place→handler対応)を作る(§7参照)。

### レーン(すべて双方向)

| レーン | 長さ | 役割 |
| --- | --- | --- |
| `charger_1` — `patrol_A` | 0.128 m | 外周リング |
| `charger_1` — `patrol_C` | 0.128 m | 外周リング |
| `patrol_A` — `patrol_B` | 0.150 m | 外周リング(上辺) |
| `patrol_C` — `patrol_D` | 0.150 m | 外周リング(下辺) |
| `patrol_B` — `charger_2` | 0.100 m | 外周リング |
| `patrol_D` — `charger_2` | 0.100 m | 外周リング |
| `patrol_A` — `patrol_C` | 0.160 m | 縦の連絡レーン |
| `patrol_B` — `patrol_D` | 0.160 m | 縦の連絡レーン |

`speed_limit` は `0`(=制限なし、フリート設定側の速度に従う)、`orientation` は未指定です。

A3のレーンが双方向のままなのは、A4と同じ2台すれ違い検証で最接近 33.4 mm
(キューブ幅32 mm超、非接触)となり、一方通行化が不要だったためです。
ただし余裕は1〜2 mm程度と小さいので、レーンを増やす・頂点を動かす場合は
再度すれ違い距離を確認してください。

### A3にドックが無い理由

A3のチャージャー頂点には `dock_name` を**付けられません**。双方向レーンは生成時に
一方通行の対に分割され、`dock_name` はチャージャー側へ向かう方向すべてに付きます。
A3の各チャージャーには流入レーンが2本あるため同じdock名が2本に重複し、
`Adapter::add_easy_fleet` が「Each dock name on a graph must be unique」として
**フリートの追加自体を拒否**します(fleet adapterが起動しません)。

A3でも精密停車したい場合は、チャージャーの手前に一方通行の進入頂点を足して
流入レーンを1本にするグラフ再設計が必要で、すれ違い距離の再検証も伴います。
現状のA3では `destination.dock` が常に `None` になり、fleet adapter は従来どおり
Nav2 のみで到着します。A4のドックについては §6 を参照してください。

## 6. `toio_a4`

![toio_a4 navグラフ](images/toio_a4_nav_graph.svg)

A4マットは 0.30 x 0.20 m しかなく、**双方向レーンでは2台がすれ違えません**。
初期実装では双方向レーン+中央の横断レーンでしたが、シミュレーションで2台が
チャージャーを入れ替わる動作を試したところ、中心間距離が最小 19.9 mm
(キューブ幅32 mm未満、つまり接触)まで接近しました。

そのため現在は **`approach_1` → `patrol_A` → `approach_2` → `patrol_B` → `approach_1`
の一方通行ループ**とし、対向流を方向で分離しています。この構成では同じ入れ替え動作で
最小距離 59.6 mm(キューブの外接直径46 mmより大)となり、接触しません。

**チャージャーはループ上ではなく、`approach_1` / `approach_2` から分岐した
短い双方向スパーの先**にあります。こうすることで、通過するだけのロボットは
チャージャー頂点に入らず、駐機中のキューブへ突っ込みません(理由は §6 のドック節)。

**ループ全体は mutex group `ring` に入っています**(4 頂点と 4 レーン。チャージャー
スパーは含めない)。ロボットはループに入る前に `ring` を取得し、スパーへ戻るまで
保持するので、**ループ上に居るのは常に 1 台**です。一方通行だけでは、片方が周回中に
もう片方がスパーから出てきたときに分岐点付近で接触しました(実機で中心間 20〜27 mm、
[toio_rmf_bringup#56](https://github.com/atinfinity/toio_rmf_bringup/issues/56))。
mutex 化後は 2 台目が `waiting to lock mutex group [ring] … held by [toio1]` と
チャージャーで待ち、1 台目が戻り次第出発します(実機 2 回とも forfeit 0・接触なし、
最接近 52 mm)。代償として 2 台同時のタスクは直列化されます。

mutex の調停は RMF の `mutex_group_supervisor` ノードが行うので、起動側
(`toio_rmf.launch.py`)に含まれている必要があります。無いと取得待ちのまま動きません。

### 頂点

| idx | 名前 | ピクセル座標 | メートル座標 | 属性 |
| --- | --- | --- | --- | --- |
| 0 | `charger_1` | (10, 20) | (0.050, -0.100) | charger / parking_spot / holding_point / **dock_name `charger_1`** |
| 1 | `approach_1` | (20, 20) | (0.100, -0.100) | holding_point(`charger_1` の分岐点) / mutex `ring` |
| 2 | `patrol_A` | (30, 12) | (0.150, -0.060) | holding_point / 荷役ポイント※ / mutex `ring` |
| 3 | `approach_2` | (40, 20) | (0.200, -0.100) | holding_point(`charger_2` の分岐点) / mutex `ring` |
| 4 | `patrol_B` | (30, 28) | (0.150, -0.140) | holding_point / 荷役ポイント※ / mutex `ring` |
| 5 | `charger_2` | (50, 20) | (0.250, -0.100) | charger / parking_spot / holding_point / **dock_name `charger_2`** |

※荷役ポイントの意味はA3の頂点表の注記を参照。チャージャーと分岐点には付けない
(deliveryの荷役でロボットをそこに留めるべきではないため)。

### レーン

周回ループ(一方通行、時計回り。4 本とも mutex `ring`):

| レーン | 長さ |
| --- | --- |
| `approach_1` → `patrol_A` | 0.064 m |
| `patrol_A` → `approach_2` | 0.064 m |
| `approach_2` → `patrol_B` | 0.064 m |
| `patrol_B` → `approach_1` | 0.064 m |

チャージャースパー(双方向):

| レーン | 長さ | 備考 |
| --- | --- | --- |
| `approach_1` → `charger_1` | 0.050 m | **ドックレーン** `charger_1`、到着姿勢 180.00° |
| `charger_1` → `approach_1` | 0.050 m | `undock_name`(RMFは解釈しない) |
| `approach_2` → `charger_2` | 0.050 m | **ドックレーン** `charger_2`、到着姿勢 0.00° |
| `charger_2` → `approach_2` | 0.050 m | `undock_name`(RMFは解釈しない) |

`patrol_A` と `patrol_B` を直接つなぐレーンは無く、両者の行き来は必ず
`approach_1` または `approach_2` を経由します。スパー長 50 mm はキューブ幅 32 mm より
大きいので、チャージャーに駐機中のキューブと分岐点に居るキューブは接触しません。

### ドック(A4のみ)

チャージャー頂点の `dock_name` により、そこへ流入するレーンが RMF の Dock イベントに
なります。fleet adapter はこのレーンを2段階で走ります — Nav2 で waypoint まで走り、
その後 `/<ns>/dock_to_pose` でキューブ内蔵のターゲット走行に精密停車させます
(toio_fleet_adapter#3)。到着姿勢は**流入レーンの向き**で、waypoint 自身の向きでは
ありません。

グラフを変更するときに壊してはいけない条件が2つあります。**どちらも実際に壊した
ことがあります。**

- **同じdock名は1本のレーンにしか付けられない。** `dock_name` は流入レーン
  **すべて**に伝播するため、2本以上に付くと `Adapter::add_easy_fleet` がフリートの
  追加自体を拒否し、fleet adapter が起動しません。双方向スパーなら流入1本(dock)・
  流出1本(undock)になるので成立します。チャージャーに2本目の入り口を足すと壊れます。
- **チャージャーを通過経路上に置いてはいけない。** キューブ内蔵のターゲット走行は
  Nav2 のコストマップもピア障害物も見ずに目標へ直進します。チャージャーがループ上に
  あった頃、自分のチャージャーへ帰る途中の機がもう一方のチャージャーを通過する際に
  ドックが発火し、そこに駐機していた機へ突っ込みました(実機で発生)。スパー構成なら
  「そのチャージャーが目的地のときだけ入る」ので、この経路が存在しません。

補足: RMF は Dock イベントの所要時間を**5秒固定**で見積もります(`parse_graph.cpp`)。
実際のドック時間とは無関係です。スパーには迂回路が無いため経路選択には影響しませんが、
タスクの見積時間は伸びます。

## 7. 頂点の命名と役割

| 名前 | 役割 | RMF側での使われ方 |
| --- | --- | --- |
| `charger_1` / `charger_2` | 充電・待機・パーキング | フリート設定でロボットのcharger名として指定。`is_parking_spot` により、アイドル時の退避先にもなる。A4では `dock_name` を持ち、流入レーンがRMFのDockイベントになる(§6参照) |
| `patrol_A`〜`patrol_D` | 巡回・搬送の目的地 | `dispatch_patrol` などのタスクでwaypoint名として指定。`pickup_dispenser` / `dropoff_ingestor` params(値はtoio_rmf_bringupのmockワークセル名)を持ち、rmf-webダッシュボードのdeliveryフォームでpickup/dropoff地点として選択できる |
| `approach_1` / `approach_2` (A4のみ) | チャージャースパーの分岐点 | 周回ループ上の頂点。チャージャーを通過経路から外すためにある(§6参照) |

`is_holding_point` はすべての頂点に付いており、交通管制で待避が必要になった際の
待機地点として使えます。充電地点は2箇所あるため、2台構成のフリートで各機に
別々のchargerを割り当てられます。

## 8. ビルドと検証

```bash
colcon build --symlink-install --packages-select toio_rmf_maps
colcon test --packages-select toio_rmf_maps   # verify_alignment.py がpytestとして走る
# あるいは単体で
python3 scripts/verify_alignment.py
```

`scripts/verify_alignment.py` は各マップについて次の4点を検証します。

1. measurementから求めたscaleがNav2 map.yamlの`resolution`と一致する
2. Nav2 map.yamlの`origin`が `[0, -H * resolution]` になっている
3. 生成されたnavグラフの各頂点が、`building.yaml`のピクセル座標から計算した
   Nav2座標と一致する(許容誤差 5 mm)
4. floorplan画像がtoio_navigationのmap画像とバイト単位で同一である

3の検証には生成物が必要なため、ビルド後に実行してください
(未ビルドの場合はnavグラフが見つからずエラーになります)。
また1・2・4はtoio_navigationパッケージ(ソースツリーの隣、またはinstall済み)を参照します。

## 9. マップを追加・変更するときは

1. `maps/<name>/<name>.building.yaml` と floorplan画像を追加する。画像は
   **toio_navigationのmap画像と同一のもの**を使う(検証4)。
2. `measurements` を最低1つ入れ、そのスケールがNav2の`resolution`と一致するようにする。
3. 対応するNav2 map.yamlの`origin`が `[0, -H * resolution, 0]` であることを確認する。
4. `scripts/verify_alignment.py` の `NAV2_MAP_FOR` にマップ名とNav2 map.yaml名を追加する。
5. ビルドして`colcon test`を通す。CMakeは`maps/*.building.yaml`をglobするため、
   CMakeLists.txtの編集は不要。

レーンを双方向にするか一方通行にするかは、マットの幅とキューブの外接直径(46 mm)から
判断してください。A4のように狭いマットでは一方通行ループが安全です。

## 関連リポジトリ

- [toio_fleet_adapter](https://github.com/atinfinity/toio_fleet_adapter) — このnavグラフを使うRMFフリートアダプタ
- [toio_rmf_bringup](https://github.com/atinfinity/toio_rmf_bringup) — システム全体の起動
- toio_navigation — Nav2用のmap.yaml / map画像の供給元
