# wind_flight_advisor

![ROS 2 Test](https://github.com/s25c1064cc-hash/wind_flight_advisor/actions/workflows/test.yml/badge.svg)

風速, 風向, 気温, 気圧を参照し, 人力飛行機・軽飛行向けの向かい風成分, 横風成分, 密度高度, 飛行可否の判定結果を出力します
鳥人間コンテストなどで使用される人力飛行機などを想定しています。

## 用語解説

- **向かい風成分: 滑走・飛行方向に対して正面から吹く風の成分 (m/s) です. 翼型からうみだせる揚力に影響を与える成分であり、機体が飛行することができるかを判断する大きな要因です
- **横風成分: 滑走・飛行方向に対して直角に吹く風の成分 (m/s) です. 機体の横滑りの原因となるため, 絶対値で評価します.
- **密度高度: 現在の気温と気圧を, 国際標準大気 (ISA) における高度に換算した値です. 気温が高い・気圧が低いほど密度高度は上がり, 空気が薄くなるため揚力や推進効率が低下します.

## 風の成分と密度高度の計算方法について

- **成分の計算**: 滑走・飛行方向 `runway_heading_deg` (既定値: `0.0` deg) と風向 `wind_direction` (deg) の相対角度を `θ = wind_direction - runway_heading_deg` とし, 以下の式で計算します.
  - 向かい風成分: `headwind = wind_speed × cos(θ)`
  - 横風成分: `crosswind = |wind_speed × sin(θ)|`
- **密度高度の近似計算**: 気圧 `P` (hPa) と気温 `T` (degC) から, 気圧高度 `PA` と標準大気温度 `ISA` を求めて算出します.
  - 気圧高度: `PA = (1 - (P / 1013.25)^0.190263) × 44330.77`
  - 標準大気温度: `ISA = 15.0 - 0.0065 × PA`
  - 密度高度: `DA = PA + 36.6 × (T - ISA)`

## 飛行可否の判定基準

| 判定 | 条件 | 意味・目安 |
| --- | --- | --- |
| `NO-GO` | 風速 `5.0` m/s 以上, 横風 `3.0` m/s 以上, または向かい風 `-1.5` m/s 未満 | 飛行を見合わせる強風・横風・追い風条件 |
（風速 `5.0` m/s 以上は鳥人間コンテストで実際に採用されている飛行判断基準であり大会をイメージした判断装置として規定しました．）
| `CAUTION` | 風速 `3.0` m/s 以上, 横風 `1.5` m/s 以上, または向かい風 `0.0` m/s 未満 | 風況に注意が必要な条件 |
| `GO` | 上記以外 | 比較的穏やかで飛行に適した風況条件 |

## 想定される入力データ

本ノードはプログラム内に外部通信処理や実機ドライバを含めず, ROS 2 のトピック経由で数値を受け取ります. 主に以下のようなデータ元を想定しています.

- **コマンドによる手動送信**: `ros2 topic pub` でテスト用の気象値を渡す
- **別ノードからの配信**: 風速計・気圧計・温度計などのセンサドライバノードや, 気象データ取得ノードと接続して連続入力する
（出力結果は1秒ごとに更新されるためライブ的に判断することが可能です。そのためには継続的に入力を得ることができるノードの使用が必要となります）
※ 起動直後など, 各トピックをまだ受信していない状態では既定値 (風速 `0.0` m/s, 風向 `0.0` deg, 気温 `15.0` degC, 気圧 `1013.25` hPa) を使用して計算します.

## ノードとトピックについて

### `wind_advisor`

入力された気象データから風速成分と密度高度を算出し, 1 秒ごとに各結果と飛行可否を更新します.

#### サブスクライブするトピック

| トピック名 | 型 | 内容 |
| --- | --- | --- |
| `/wind/speed` | `std_msgs/msg/Float64` | 風速 [m/s] |
| `/wind/direction` | `std_msgs/msg/Float64` | 風向 [deg] (0: 北, 90: 東, 180: 南, 270: 西) |
| `/env/temperature` | `std_msgs/msg/Float64` | 気温 [degC] |
| `/env/pressure` | `std_msgs/msg/Float64` | 気圧 [hPa] |

#### パブリッシュするトピック

| トピック名 | 型 | 内容 |
| --- | --- | --- |
| `/flight/headwind` | `std_msgs/msg/Float64` | 向かい風成分 [m/s] (追い風は負値) |
| `/flight/crosswind` | `std_msgs/msg/Float64` | 横風成分 [m/s] (絶対値) |
| `/flight/density_altitude` | `std_msgs/msg/Float64` | 密度高度 [m] |
| `/flight/advice` | `std_msgs/msg/String` | 飛行可否判定 (`GO` / `CAUTION` / `NO-GO`) |

#### パラメータ

- `runway_heading_deg`: 滑走・飛行方向 [deg] (既定値: `0.0`)

## 使い方

### 1. ノードの起動
（コピーしてそのまま使用できるように$ の記載を省いております）

```bash
 ros2 run wind_flight_advisor wind_advisor
```

滑走路や飛行コースの向きを指定して起動する場合は, パラメータを渡します (例: `90.0` deg 方向).

```bash
 ros2 run wind_flight_advisor wind_advisor --ros-args -p runway_heading_deg:=90.0
```

### 2. 出力の確認

別のターミナルで出力トピックを監視します.

```bash
 ros2 topic echo /flight/advice
```

向かい風成分, 横風成分, 密度高度を確認する場合は, トピック名をそれぞれ `/flight/headwind`, `/flight/crosswind`, `/flight/density_altitude` に変更します.

### 3. 気象データの送信例

さらに別のターミナルから気象データを送信します.

```bash
 ros2 topic pub --once /wind/speed std_msgs/msg/Float64 "{data: 2.0}"
 ros2 topic pub --once /wind/direction std_msgs/msg/Float64 "{data: 0.0}"
 ros2 topic pub --once /env/temperature std_msgs/msg/Float64 "{data: 15.0}"
 ros2 topic pub --once /env/pressure std_msgs/msg/Float64 "{data: 1013.25}"
```

出力例 (`/flight/advice`):

```text
data: GO (wind=2.00 m/s, head=2.00 m/s)
```

## 注意事項

- 密度高度は国際標準大気 (ISA) に基づく近似計算であり, 湿度や局所的な気圧変化は考慮していません.
- 判定結果は参考値です. 実際の飛行判断は気象情報や機体条件を踏まえて行ってください.

## 想定されていない数値入力の対応について

ノード起動中に想定外の値が入力された場合, クラッシュさせずに以下のように処理します.

| 条件 | ノードの挙動 |
| --- | --- |
| 風速に負の値を入力した場合 | `0.0` m/s に丸めて扱う |
| 風向に `0` 未満や `360` 以上の値を入力した場合 | `360` で割った余り (`0`〜`360` deg) に正規化する |
| 気圧に `0.0` hPa 以下の値を入力した場合 | 更新せず, 直前の有効な気圧値を保持する |

## 必要なソフトウェア

- Ubuntu 24.04
- ROS 2 Jazzy Jalisco
- Python 3.12
- `rclpy`
- `std_msgs`

## テスト環境

- Ubuntu 24.04 (GitHub Actions / `osrf/ros:jazzy-desktop`)

## ライセンス

- このソフトウェアパッケージは, 3 条項 BSD ライセンスの下, 再頒布および使用が許可されます.
- © 2026 Kenshin Taniguchi
